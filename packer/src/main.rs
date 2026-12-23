//! `ee-pack`: packs an art pack's folder into the one file Pyreal opens, byte for byte as its
//! `pyreal-art pack --layout 2` packs it, with only the code that packing runs.
//!
//! ```text
//! ee-pack <folder> [--out <file>] [--check]
//! ```
//!
//! The file is `--out`, or `<folder>.dat` beside the folder. Each record is stored as a zstd frame
//! where that is shorter. With `--check` it writes nothing and says whether that file is what the
//! folder packs into now, and which records are not.
//!
//! Where each module comes from in Pyreal, trimmed to what packing runs:
//!
//! - `pack`: `tools/art/src/pack.rs`, and this file from `tools/art/src/main.rs`.
//! - `art_pack`, `packed`, `images`, `materials`, `gltf`, `cards`: the `pyreal-art-pack` crate
//!   (`pyreal/client/crates/art-pack/src/`), `art_pack` from its `lib.rs`.
//! - `block_codec`, `block_reuse`: `pyreal-codecs` (`pyreal/client/crates/codecs/src/`).
//! - `manifest`: `pyreal-assets` (`core/assets/src/art_pack.rs`, `fingerprint.rs`).
//! - `dat`: `pyreal-dat` (`core/dat/src/write.rs`, `container.rs`, `layout.rs`, `btree.rs`).
//! - `math`: `pyreal-primitives` (`core/primitives/src/num/math.rs`).

mod art_pack;
mod block_codec;
mod block_reuse;
mod cards;
mod dat;
mod gltf;
mod images;
mod manifest;
mod materials;
mod math;
mod pack;
mod packed;

use std::path::PathBuf;
use std::process::ExitCode;

use images::Image;
use pack::Freshness;

const USAGE: &str = "ee-pack <folder> [--out <file>] [--check]";

/// The folder, its file and whether it only checks.
fn options(args: &[String]) -> Result<(PathBuf, PathBuf, bool), String> {
    let mut dir = None;
    let mut out = None;
    let mut check = false;
    let mut it = args.iter();
    while let Some(a) = it.next() {
        match a.as_str() {
            "--out" => {
                out = Some(PathBuf::from(
                    it.next().ok_or_else(|| format!("{a} needs a value"))?,
                ));
            }
            "--check" => check = true,
            other if dir.is_none() && !other.starts_with("--") => dir = Some(PathBuf::from(other)),
            other => return Err(format!("unknown argument {other:?}")),
        }
    }
    let dir = dir.ok_or("no folder named")?;
    let out = out.unwrap_or_else(|| pack::default_out(&dir));
    Ok((dir, out, check))
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let (dir, out, check) = match options(&args) {
        Ok(o) => o,
        Err(e) => {
            eprintln!("ee-pack: {e}\nusage: {USAGE}");
            return ExitCode::FAILURE;
        }
    };
    let started = std::time::Instant::now();
    if check {
        return match pack::check(&dir, &out) {
            Ok(Freshness::Current) => {
                println!("{} is what {} packs into", out.display(), dir.display());
                ExitCode::SUCCESS
            }
            Ok(Freshness::Stale(lines)) => {
                eprintln!("{} is stale; pack {} again", out.display(), dir.display());
                for line in lines {
                    eprintln!("  {line}");
                }
                ExitCode::FAILURE
            }
            Ok(Freshness::Missing) => {
                eprintln!("{} is not there; pack {}", out.display(), dir.display());
                ExitCode::FAILURE
            }
            Err(e) => {
                eprintln!("ee-pack: {e}");
                ExitCode::FAILURE
            }
        };
    }
    match pack::pack(&dir, &out) {
        Ok(r) => {
            for problem in &r.problems {
                eprintln!("left out: {problem}");
            }
            println!(
                "wrote {}: the {:?} pack, {} records, {} MB, in {:.1} s",
                r.out.display(),
                r.name,
                r.records,
                r.bytes.div_ceil(1 << 20),
                started.elapsed().as_secs_f64()
            );
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("ee-pack: {e}");
            ExitCode::FAILURE
        }
    }
}
