use crate::image::plane::LumaPlane;
use crate::image::resize::downsample_block_mean;

pub const DHASH_WIDTH: usize = 9;
pub const DHASH_HEIGHT: usize = 8;

pub fn dhash_bits(plane: &LumaPlane) -> u64 {
    let reduced = downsample_block_mean(plane, DHASH_WIDTH, DHASH_HEIGHT);
    let mut bits = 0_u64;
    for row in 0..DHASH_HEIGHT {
        for column in 0..DHASH_WIDTH - 1 {
            let left = reduced.sample(column, row);
            let right = reduced.sample(column + 1, row);
            bits = (bits << 1) | u64::from(left > right);
        }
    }
    bits
}

pub fn dhash_hex(plane: &LumaPlane) -> String {
    format!("{:016x}", dhash_bits(plane))
}

pub fn dhash_from_rgb(pixels: &[u8], width: usize, height: usize) -> String {
    let plane = LumaPlane::from_rgb(pixels, width, height);
    dhash_hex(&plane)
}

#[cfg(test)]
mod tests {
    use super::{dhash_bits, dhash_hex};
    use crate::image::plane::LumaPlane;

    #[test]
    fn flat_plane_has_zero_hash() {
        let plane = LumaPlane {
            width: 12,
            height: 12,
            samples: vec![50.0; 144],
        };
        assert_eq!(dhash_bits(&plane), 0);
        assert_eq!(dhash_hex(&plane), "0000000000000000");
    }

    #[test]
    fn descending_columns_produce_nonzero_hash() {
        let mut samples = vec![0.0_f32; 144];
        for y in 0..12 {
            for x in 0..12 {
                samples[y * 12 + x] = (12 - x) as f32 * 10.0;
            }
        }
        let plane = LumaPlane {
            width: 12,
            height: 12,
            samples,
        };
        assert_ne!(dhash_bits(&plane), 0);
        assert_eq!(dhash_hex(&plane).len(), 16);
    }
}
