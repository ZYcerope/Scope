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

pub fn coarse_entropy(pixels: &[u8]) -> f64 {
    let histogram = luminance_histogram32(pixels);
    histogram.entropy_bits(COARSE_BIN_COUNT)
}

#[cfg(test)]
mod tests {
    use super::coarse_entropy;

    #[test]
    fn uniform_input_has_zero_entropy() {
        let pixels = vec![128_u8; 300];
        assert!(coarse_entropy(&pixels).abs() < 0.0001);
    }

    #[test]
    fn mixed_input_has_positive_entropy() {
        let mut pixels = Vec::new();
        for index in 0..300 {
            let value = (index % 256) as u8;
            pixels.extend_from_slice(&[value, value, value]);
        }
        assert!(coarse_entropy(&pixels) > 4.0);
    }
}
