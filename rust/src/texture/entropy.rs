use crate::stats::histogram::Histogram;

pub const COARSE_BIN_COUNT: usize = 32;

pub fn luminance_histogram32(pixels: &[u8]) -> Histogram<COARSE_BIN_COUNT> {
    let mut histogram = Histogram::<COARSE_BIN_COUNT>::new(0.0, 256.0);
    for pixel in pixels.chunks_exact(3) {
        let luminance = 0.2126 * f64::from(pixel[0])
            + 0.7152 * f64::from(pixel[1])
            + 0.0722 * f64::from(pixel[2]);
        histogram.push(luminance);
    }
    histogram
}

pub fn shannon_entropy(probabilities: &[f64]) -> f64 {
    let mut entropy = 0.0;
    for probability in probabilities {
        if *probability > 0.0 {
            entropy -= probability * probability.log2();
        }
    }
    entropy
}

pub fn coarse_entropy(pixels: &[u8]) -> (f64, f64, usize) {
    let histogram = luminance_histogram32(pixels);
    let entropy = histogram.entropy_bits(COARSE_BIN_COUNT);
    (entropy, histogram.stddev(), histogram.dominant_bucket())
}

#[cfg(test)]
mod tests {
    use super::{coarse_entropy, shannon_entropy};

    #[test]
    fn uniform_input_has_zero_entropy() {
        let pixels = vec![128_u8; 300];
        let (entropy, stddev, dominant) = coarse_entropy(&pixels);
        assert!(entropy.abs() < 0.0001);
        assert!(stddev.abs() < 1.0);
        assert_eq!(dominant, 16);
    }

    #[test]
    fn shannon_entropy_of_two_equal_events_is_one_bit() {
        assert!((shannon_entropy(&[0.5, 0.5]) - 1.0).abs() < 0.0001);
        assert!((shannon_entropy(&[1.0, 0.0, 0.0])).abs() < 0.0001);
    }
}
