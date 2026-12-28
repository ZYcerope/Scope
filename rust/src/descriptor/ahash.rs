use crate::image::plane::LumaPlane;
use crate::image::resize::downsample_block_mean;

pub const AHASH_SIDE: usize = 8;

pub fn ahash_bits(plane: &LumaPlane) -> u64 {
    let reduced = downsample_block_mean(plane, AHASH_SIDE, AHASH_SIDE);
    let mean = reduced.mean();
    let mut bits = 0_u64;
    for value in &reduced.samples {
        bits = (bits << 1) | u64::from(f64::from(*value) >= mean);
    }
    bits
}

pub fn ahash_hex(plane: &LumaPlane) -> String {
    format!("{:016x}", ahash_bits(plane))
}

#[cfg(test)]
mod tests {
    use super::{ahash_bits, ahash_hex};
    use crate::image::plane::LumaPlane;

    #[test]
    fn uniform_plane_has_all_bits_set_since_values_equal_mean() {
        let plane = LumaPlane {
            width: 8,
            height: 8,
            samples: vec![30.0; 64],
        };
        assert_eq!(ahash_bits(&plane), u64::MAX);
        assert_eq!(ahash_hex(&plane), "ffffffffffffffff");
    }

    #[test]
    fn half_dark_half_bright_splits_bits() {
        let mut samples = vec![0.0_f32; 64];
        for y in 0..8 {
            for x in 0..8 {
                samples[y * 8 + x] = if x < 4 { 10.0 } else { 200.0 };
            }
        }
        let plane = LumaPlane {
            width: 8,
            height: 8,
            samples,
        };
        let bits = ahash_bits(&plane);
        assert_ne!(bits, 0);
        assert_ne!(bits, u64::MAX);
    }
}
