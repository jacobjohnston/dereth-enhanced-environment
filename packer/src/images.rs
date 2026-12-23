//! An art pack's pictures: PNG files read into eight bits a channel, with every smaller level
//! made from the one above, then compressed in blocks ([`compressed`]) where they are drawn from
//! blocks.
//!
//! A colour picture's levels are averaged in linear light, so a level is not darker than the
//! picture it shrinks. A cut-out picture's alpha is scaled at each level so the share of it that
//! passes the cut stays the share the full picture passes: needles and leaves keep their
//! coverage with distance instead of thinning away.

use std::sync::Arc;

pub use crate::block_codec::BlockFormat;

/// A decoded picture with its levels: four bytes a texel, or compressed in blocks.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Image {
    /// The largest level's width, texels.
    pub width: u32,
    /// The largest level's height, texels.
    pub height: u32,
    /// Whether it holds colour in the display's encoding, rather than data.
    pub srgb: bool,
    /// Every level, largest first: four bytes a texel, or the level's blocks in [`Self::format`].
    pub levels: Vec<Arc<Vec<u8>>>,
    /// The blocks the levels are compressed in; `None` for four bytes a texel.
    pub format: Option<BlockFormat>,
}

/// How a picture's blocks are chosen ([`compressed`]).
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Blocks {
    /// Each the nearest to its texels.
    Nearest,
    /// Each made to repeat one before it where that loses little, so a zstd frame of the picture is
    /// shorter: a bit saved is worth this squared error
    /// ([`crate::block_reuse::reuse`]).
    Repeating(f32),
}

impl Blocks {
    /// What a compressed pack's pictures are made with: about two thirds of the length, with no
    /// difference seen beside the nearest.
    pub const SMALL: Self = Self::Repeating(8.0);

    /// These with a quarter of the error, for a picture whose alpha is a depth or whose three
    /// channels are a direction.
    #[must_use]
    pub fn finer(self) -> Self {
        match self {
            Self::Nearest => Self::Nearest,
            Self::Repeating(worth) => Self::Repeating(worth / 4.0),
        }
    }
}

/// `image` with every level compressed to `format`, its blocks chosen as `blocks` says: BC4 keeps red, BC5 red and green, BC7 all
/// four. A picture already compressed, or whose sides are not whole blocks of four (which the
/// device does not take in blocks), is returned as it is.
#[must_use]
pub fn compressed(image: Image, format: BlockFormat, blocks: Blocks) -> Image {
    if image.format.is_some() || !image.width.is_multiple_of(4) || !image.height.is_multiple_of(4) {
        return image;
    }
    let levels = (0u32..)
        .zip(&image.levels)
        .map(|(k, level)| {
            let (w, h) = ((image.width >> k).max(1), (image.height >> k).max(1));
            let mut made = crate::block_codec::encode(format, w, h, level);
            if let Blocks::Repeating(worth) = blocks {
                crate::block_reuse::reuse(format, w, h, level, &mut made, worth);
            }
            Arc::new(made)
        })
        .collect();
    Image {
        levels,
        format: Some(format),
        ..image
    }
}

/// The PNG in `bytes`, as four bytes a texel.
///
/// # Errors
/// What the PNG decoder said, as a sentence.
pub fn decode_png(bytes: &[u8]) -> Result<(u32, u32, Vec<u8>), String> {
    let mut decoder = png::Decoder::new(std::io::Cursor::new(bytes));
    decoder.set_transformations(png::Transformations::normalize_to_color8());
    let mut reader = decoder.read_info().map_err(|e| format!("not a PNG: {e}"))?;
    let mut buf = vec![0; reader.output_buffer_size()];
    let info = reader
        .next_frame(&mut buf)
        .map_err(|e| format!("the PNG will not decode: {e}"))?;
    let (w, h) = (info.width, info.height);
    let texels = (w as usize) * (h as usize);
    let rgba = match info.color_type {
        png::ColorType::Rgba => buf[..texels * 4].to_vec(),
        png::ColorType::Rgb => buf[..texels * 3]
            .as_chunks::<3>()
            .0
            .iter()
            .flat_map(|c| [c[0], c[1], c[2], 255])
            .collect(),
        png::ColorType::GrayscaleAlpha => buf[..texels * 2]
            .as_chunks::<2>()
            .0
            .iter()
            .flat_map(|c| [c[0], c[0], c[0], c[1]])
            .collect(),
        png::ColorType::Grayscale => buf[..texels]
            .iter()
            .flat_map(|g| [*g, *g, *g, 255])
            .collect(),
        png::ColorType::Indexed => return Err("an indexed PNG was not expanded".into()),
    };
    Ok((w, h, rgba))
}

/// `rgba` (`width` by `height`) stretched to the next whole block of four texels on each side,
/// each texel the bilinear mix of the four nearest, clamped at the edges; as it is where its
/// sides are whole blocks already. A model's coordinates into its picture run from edge to edge,
/// so the stretched picture lies where the picture did, and the device takes it in blocks.
#[must_use]
pub fn to_whole_blocks(width: u32, height: u32, rgba: Vec<u8>) -> (u32, u32, Vec<u8>) {
    let (nw, nh) = (width.next_multiple_of(4), height.next_multiple_of(4));
    if (nw, nh) == (width, height) || width == 0 || height == 0 {
        return (width, height, rgba);
    }
    (nw, nh, stretched(width, height, &rgba, nw, nh))
}

/// `rgba` (`width` by `height`) stretched to `nw` by `nh`, each texel the bilinear mix of the
/// four nearest, clamped at the edges: the picture lies edge to edge where it did.
#[must_use]
pub fn stretched(width: u32, height: u32, rgba: &[u8], nw: u32, nh: u32) -> Vec<u8> {
    if (nw, nh) == (width, height) || width == 0 || height == 0 {
        return rgba.to_vec();
    }
    let (w, h) = (width as usize, height as usize);
    let mut out = Vec::with_capacity((nw as usize) * (nh as usize) * 4);
    #[allow(
        clippy::cast_precision_loss,
        clippy::cast_possible_truncation,
        clippy::cast_sign_loss
    )]
    // Texel coordinates of pictures far smaller than a float's exact range.
    for y in 0..nh as usize {
        let fy = ((y as f32 + 0.5) * h as f32 / nh as f32 - 0.5).clamp(0.0, (h - 1) as f32);
        let (y0, ty) = (fy.floor() as usize, fy.fract());
        let y1 = (y0 + 1).min(h - 1);
        for x in 0..nw as usize {
            let fx = ((x as f32 + 0.5) * w as f32 / nw as f32 - 0.5).clamp(0.0, (w - 1) as f32);
            let (x0, tx) = (fx.floor() as usize, fx.fract());
            let x1 = (x0 + 1).min(w - 1);
            for c in 0..4 {
                let at = |xx: usize, yy: usize| f32::from(rgba[(yy * w + xx) * 4 + c]);
                let top = at(x0, y0) + (at(x1, y0) - at(x0, y0)) * tx;
                let bottom = at(x0, y1) + (at(x1, y1) - at(x0, y1)) * tx;
                out.push((top + (bottom - top) * ty + 0.5).clamp(0.0, 255.0) as u8);
            }
        }
    }
    out
}

/// The width and height of the PNG in `bytes`, from its header alone.
///
/// # Errors
/// What the PNG decoder said, as a sentence.
pub fn png_size(bytes: &[u8]) -> Result<(u32, u32), String> {
    let decoder = png::Decoder::new(std::io::Cursor::new(bytes));
    let reader = decoder.read_info().map_err(|e| format!("not a PNG: {e}"))?;
    let info = reader.info();
    Ok((info.width, info.height))
}

/// `f` of each of `items`, in their order, the items shared out among the machine's threads as
/// each finishes (on the calling thread alone where there are none to share).
pub fn par_map<T: Send, R: Send>(items: Vec<T>, f: &(dyn Fn(T) -> R + Sync)) -> Vec<R> {
    use std::sync::atomic::{AtomicUsize, Ordering};
    use std::sync::{Mutex, PoisonError};
    let threads = std::thread::available_parallelism().map_or(1, std::num::NonZeroUsize::get);
    let threads = threads.min(items.len());
    if threads <= 1 {
        return items.into_iter().map(f).collect();
    }
    let n = items.len();
    let given: Vec<Mutex<Option<T>>> = items.into_iter().map(|t| Mutex::new(Some(t))).collect();
    let made: Vec<Mutex<Option<R>>> = (0..n).map(|_| Mutex::new(None)).collect();
    let next = AtomicUsize::new(0);
    std::thread::scope(|scope| {
        for _ in 0..threads {
            scope.spawn(|| loop {
                let i = next.fetch_add(1, Ordering::Relaxed);
                if i >= n {
                    break;
                }
                let item = given[i]
                    .lock()
                    .unwrap_or_else(PoisonError::into_inner)
                    .take();
                if let Some(item) = item {
                    let r = f(item);
                    *made[i].lock().unwrap_or_else(PoisonError::into_inner) = Some(r);
                }
            });
        }
    });
    made.into_iter()
        .filter_map(|m| m.into_inner().unwrap_or_else(PoisonError::into_inner))
        .collect()
}

fn to_linear(v: u8) -> f32 {
    let c = f32::from(v) / 255.0;
    if c <= 0.04045 {
        c / 12.92
    } else {
        crate::math::powf((c + 0.055) / 1.055, 2.4)
    }
}

fn to_byte(linear: f32, srgb: bool) -> u8 {
    let c = linear.clamp(0.0, 1.0);
    let e = if !srgb {
        c
    } else if c <= 0.003_130_8 {
        c * 12.92
    } else {
        1.055 * crate::math::powf(c, 1.0 / 2.4) - 0.055
    };
    // LINT-OK: a 0..1 value scaled to 0..255 and rounded. Not a truncation of anything signed.
    #[allow(clippy::cast_possible_truncation, clippy::cast_sign_loss)]
    let b = (e * 255.0 + 0.5) as u8;
    b
}

/// The level below `level` (`w` by `h`): each texel the average of the two by two above it, in
/// linear light for a colour picture.
fn shrink(level: &[u8], w: u32, h: u32, srgb: bool) -> (u32, u32, Vec<u8>) {
    let (nw, nh) = ((w / 2).max(1), (h / 2).max(1));
    let mut out = Vec::with_capacity((nw * nh * 4) as usize);
    let lut: Vec<f32> = (0..=255u8).map(to_linear).collect();
    for y in 0..nh {
        for x in 0..nw {
            let mut sum = [0.0f32; 4];
            for (dx, dy) in [(0, 0), (1, 0), (0, 1), (1, 1)] {
                let sx = (x * 2 + dx).min(w - 1);
                let sy = (y * 2 + dy).min(h - 1);
                let i = ((sy * w + sx) * 4) as usize;
                for c in 0..3 {
                    sum[c] += if srgb {
                        lut[level[i + c] as usize]
                    } else {
                        f32::from(level[i + c]) / 255.0
                    };
                }
                sum[3] += f32::from(level[i + 3]) / 255.0;
            }
            for (c, s) in sum.iter().enumerate() {
                out.push(to_byte(s / 4.0, srgb && c < 3));
            }
        }
    }
    (nw, nh, out)
}

/// The share of `level`'s texels whose alpha, scaled by `scale`, passes `cutoff`.
fn coverage(level: &[u8], cutoff: f32, scale: f32) -> f32 {
    let texels = level.len() / 4;
    if texels == 0 {
        return 0.0;
    }
    let passing = level
        .as_chunks::<4>()
        .0
        .iter()
        .filter(|t| f32::from(t[3]) / 255.0 * scale >= cutoff)
        .count();
    #[allow(clippy::cast_precision_loss)] // a share of texel counts
    let share = passing as f32 / texels as f32;
    share
}

/// `level`'s alpha scaled so the share passing `cutoff` is `wanted`, as near as a search finds.
fn keep_coverage(level: &mut [u8], cutoff: f32, wanted: f32) {
    let (mut lo, mut hi) = (0.0f32, 4.0f32);
    for _ in 0..12 {
        let mid = (lo + hi) * 0.5;
        if coverage(level, cutoff, mid) < wanted {
            lo = mid;
        } else {
            hi = mid;
        }
    }
    for t in level.as_chunks_mut::<4>().0.iter_mut() {
        t[3] = to_byte(f32::from(t[3]) / 255.0 * hi, false);
    }
}

/// `rgba` (`width` by `height`) with every smaller level down to one texel. A colour picture
/// (`srgb`) is averaged in linear light; a cut-out picture (`cutoff`) keeps its coverage.
#[must_use]
pub fn with_levels(
    width: u32,
    height: u32,
    rgba: Vec<u8>,
    srgb: bool,
    cutoff: Option<f32>,
) -> Image {
    let wanted = cutoff.map(|c| coverage(&rgba, c, 1.0));
    let mut levels = vec![Arc::new(rgba)];
    let (mut w, mut h) = (width, height);
    while w > 1 || h > 1 {
        let (nw, nh, mut next) =
            shrink(levels.last().map_or(&[][..], |l| l.as_slice()), w, h, srgb);
        if let (Some(c), Some(share)) = (cutoff, wanted) {
            keep_coverage(&mut next, c, share);
        }
        levels.push(Arc::new(next));
        (w, h) = (nw, nh);
    }
    Image {
        width,
        height,
        srgb,
        levels,
        format: None,
    }
}

/// The level below a far picture's `level` (`w` by `h`): for its colour picture (`srgb`), each
/// texel's colour the average of the two by two above it weighted by their coverage, in linear
/// light, and its coverage their plain average, so a level holds the share of it the model
/// covers; for its normal picture, the normal the plain average and the depth in alpha the
/// nearest of the four, so a texel stands where the nearest surface it covers does.
fn shrink_view(level: &[u8], w: u32, h: u32, srgb: bool) -> (u32, u32, Vec<u8>) {
    let (nw, nh) = ((w / 2).max(1), (h / 2).max(1));
    let mut out = Vec::with_capacity((nw * nh * 4) as usize);
    let lut: Vec<f32> = (0..=255u8).map(to_linear).collect();
    for y in 0..nh {
        for x in 0..nw {
            let mut texels = [[0.0f32; 4]; 4];
            for (k, (dx, dy)) in [(0, 0), (1, 0), (0, 1), (1, 1)].into_iter().enumerate() {
                let sx = (x * 2 + dx).min(w - 1);
                let sy = (y * 2 + dy).min(h - 1);
                let i = ((sy * w + sx) * 4) as usize;
                for c in 0..3 {
                    texels[k][c] = if srgb {
                        lut[level[i + c] as usize]
                    } else {
                        f32::from(level[i + c]) / 255.0
                    };
                }
                texels[k][3] = f32::from(level[i + 3]) / 255.0;
            }
            if srgb {
                let cover: f32 = texels.iter().map(|t| t[3]).sum();
                for c in 0..3 {
                    let v = if cover > 1e-4 {
                        texels.iter().map(|t| t[c] * t[3]).sum::<f32>() / cover
                    } else {
                        texels.iter().map(|t| t[c]).sum::<f32>() / 4.0
                    };
                    out.push(to_byte(v, true));
                }
                out.push(to_byte(cover / 4.0, false));
            } else {
                for c in 0..3 {
                    out.push(to_byte(
                        texels.iter().map(|t| t[c]).sum::<f32>() / 4.0,
                        false,
                    ));
                }
                let nearest = texels.iter().map(|t| t[3]).fold(f32::MAX, f32::min);
                out.push(to_byte(nearest, false));
            }
        }
    }
    (nw, nh, out)
}

/// `rgba` (`width` by `height`), a picture of a level of pictures of its model seen from round
/// it, with every smaller level down to one texel, as [`shrink_view`] makes them.
#[must_use]
pub fn with_view_levels(width: u32, height: u32, rgba: Vec<u8>, srgb: bool) -> Image {
    let mut levels = vec![Arc::new(rgba)];
    let (mut w, mut h) = (width, height);
    while w > 1 || h > 1 {
        let (nw, nh, next) =
            shrink_view(levels.last().map_or(&[][..], |l| l.as_slice()), w, h, srgb);
        levels.push(Arc::new(next));
        (w, h) = (nw, nh);
    }
    Image {
        width,
        height,
        srgb,
        levels,
        format: None,
    }
}
