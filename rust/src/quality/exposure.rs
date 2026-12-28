use crate::image::plane::LumaPlane;
use crate::stats::Moments;

#[derive(Clone, Copy, Debug, Default)]
pub struct ExposureSummary {
    pub shadow_ratio: f64,
    pub highlight_ratio: f64,
    pub balanced_illumination: f64,
    pub skewness: f64,
    pub kurtosis: f64,
    pub vertical_imbalance: f64,
    pub horizontal_imbalance: f64,
}

pub fn exposure_summary(plane: &LumaPlane) -> ExposureSummary {
    if plane.width < 2 || plane.height < 2 {
        return ExposureSummary {
            balanced_illumination: 1.0,
            ..ExposureSummary::default()
        };
    }
    let mut moments = Moments::default();
    let mut shadows = 0_u64;
    let mut highlights = 0_u64;
    let mut total = 0_u64;
    let mut sum2 = 0.0;
    let mut sum3 = 0.0;
    let mut sum4 = 0.0;
    for value in &plane.samples {
        let sample = f64::from(*value);
        moments.push(sample);
        total += 1;
        if sample < 8.0 {
            shadows += 1;
        }
        if sample > 247.0 {
            highlights += 1;
        }
    }
    let mean = moments.mean;
    for value in &plane.samples {
        let delta = f64::from(*value) - mean;
        let squared = delta * delta;
        let weight = 1.0 / total as f64;
        sum2 += squared * weight;
        sum3 += squared * delta * weight;
        sum4 += squared * squared * weight;
    }
    let deviation = sum2.max(0.0).sqrt();
    let mut skewness = 0.0;
    let mut kurtosis = 0.0;
    if deviation > 0.0 {
        skewness = sum3 / (deviation * deviation * deviation);
        kurtosis = sum4 / (deviation * deviation * deviation * deviation) - 3.0;
    }

    let middle_x = plane.width / 2;
    let middle_y = plane.height / 2;
    let quadrants = [
        plane.region_mean(0, middle_x, 0, middle_y),
        plane.region_mean(middle_x, plane.width, 0, middle_y),
        plane.region_mean(0, middle_x, middle_y, plane.height),
        plane.region_mean(middle_x, plane.width, middle_y, plane.height),
    ];
    let mut minimum = f64::INFINITY;
    let mut maximum = f64::NEG_INFINITY;
    for value in quadrants {
        minimum = minimum.min(value);
        maximum = maximum.max(value);
    }
    let balanced_illumination = (1.0 - (maximum - minimum) / 255.0).clamp(0.0, 1.0);
    let top = 0.5 * (quadrants[0] + quadrants[1]);
    let bottom = 0.5 * (quadrants[2] + quadrants[3]);
    let left = 0.5 * (quadrants[0] + quadrants[2]);
    let right = 0.5 * (quadrants[1] + quadrants[3]);
    let total_f = total.max(1) as f64;
    ExposureSummary {
        shadow_ratio: shadows as f64 / total_f,
        highlight_ratio: highlights as f64 / total_f,
        balanced_illumination,
        skewness,
        kurtosis,
        vertical_imbalance: (top - bottom) / 255.0,
        horizontal_imbalance: (left - right) / 255.0,
    }
}

#[cfg(test)]
mod tests {
    use super::exposure_summary;
    use crate::image::plane::LumaPlane;

    #[test]
    fn uniform_plane_is_balanced_and_symmetric() {
        let plane = LumaPlane {
            width: 8,
            height: 8,
            samples: vec![120.0; 64],
        };
        let summary = exposure_summary(&plane);
        assert!(summary.shadow_ratio.abs() < 0.0001);
        assert!(summary.highlight_ratio.abs() < 0.0001);
        assert!((summary.balanced_illumination - 1.0).abs() < 0.0001);
        assert!(summary.skewness.abs() < 0.0001);
        assert!(summary.kurtosis.abs() < 0.0001);
    }

    #[test]
    fn split_plane_reports_clipping_and_imbalance() {
        let mut samples = vec![0.0_f32; 64];
        for y in 0..8 {
            for x in 0..8 {
                samples[y * 8 + x] = if x < 4 { 0.0 } else { 255.0 };
            }
        }
        let plane = LumaPlane {
            width: 8,
            height: 8,
            samples,
        };
        let summary = exposure_summary(&plane);
        assert!((summary.shadow_ratio - 0.5).abs() < 0.0001);
        assert!((summary.highlight_ratio - 0.5).abs() < 0.0001);
        assert!(summary.balanced_illumination < 0.01);
        assert!(summary.horizontal_imbalance.abs() > 0.4);
    }
}
