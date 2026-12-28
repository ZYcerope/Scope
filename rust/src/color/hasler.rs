use crate::color::convert::Rgb;

#[derive(Clone, Copy, Debug, Default)]
pub struct ColourSummary {
    pub chromatic_ratio: f64,
    pub hue_entropy: f64,
}

pub fn colour_summary(pixels: &[u8]) -> ColourSummary {
    let mut chromatic = 0_u64;
    let mut hue_bins = [0_u64; 12];
    let mut count = 0_u64;
    for pixel in pixels.chunks_exact(3) {
        let rgb = Rgb::from_pixel(pixel);
        if rgb.saturation_hsv() >= 0.25 {
            chromatic += 1;
            let bucket = ((rgb.hue() / 30.0).floor() as usize).min(11);
            hue_bins[bucket] += 1;
        }
        count += 1;
    }
    if count == 0 {
        return ColourSummary::default();
    }
    let chromatic_total: u64 = hue_bins.iter().sum();
    let mut hue_entropy = 0.0;
    if chromatic_total > 0 {
        for bin in hue_bins {
            if bin > 0 {
                let probability = bin as f64 / chromatic_total as f64;
                hue_entropy -= probability * probability.log2();
            }
        }
    }
    ColourSummary {
        chromatic_ratio: chromatic as f64 / count as f64,
        hue_entropy,
    }
}

#[cfg(test)]
mod tests {
    use super::colour_summary;

    #[test]
    fn gray_field_is_achromatic() {
        let pixels = vec![90_u8; 300];
        let summary = colour_summary(&pixels);
        assert!(summary.chromatic_ratio.abs() < 0.0001);
        assert!(summary.hue_entropy.abs() < 0.0001);
    }

    #[test]
    fn saturated_red_field_reports_full_chromatic_ratio() {
        let mut pixels = vec![0_u8; 300];
        for pixel in pixels.chunks_exact_mut(3) {
            pixel[0] = 255;
        }
        let summary = colour_summary(&pixels);
        assert!((summary.chromatic_ratio - 1.0).abs() < 0.0001);
        assert!(summary.hue_entropy.abs() < 0.0001);
    }
}
