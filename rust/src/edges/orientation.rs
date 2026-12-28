use crate::image::plane::LumaPlane;

pub const ORIENTATION_BINS: usize = 8;
const ORIENTATION_STEP: f64 = std::f64::consts::TAU / ORIENTATION_BINS as f64;

#[derive(Clone, Copy, Debug, Default)]
pub struct OrientationSummary {
    pub bins: [f64; ORIENTATION_BINS],
    pub dominant_bin: usize,
    pub sample_count: u64,
    pub entropy: f64,
}

pub fn orientation_summary(plane: &LumaPlane) -> OrientationSummary {
    let mut counts = [0_u64; ORIENTATION_BINS];
    let mut samples = 0_u64;
    if plane.width < 3 || plane.height < 3 {
        return OrientationSummary::default();
    }
    for y in 1..plane.height - 1 {
        let top = (y - 1) * plane.width;
        let middle = y * plane.width;
        let bottom = (y + 1) * plane.width;
        for x in 1..plane.width - 1 {
            let top_left = f64::from(plane.samples[top + x - 1]);
            let top_center = f64::from(plane.samples[top + x]);
            let top_right = f64::from(plane.samples[top + x + 1]);
            let middle_left = f64::from(plane.samples[middle + x - 1]);
            let middle_right = f64::from(plane.samples[middle + x + 1]);
            let bottom_left = f64::from(plane.samples[bottom + x - 1]);
            let bottom_center = f64::from(plane.samples[bottom + x]);
            let bottom_right = f64::from(plane.samples[bottom + x + 1]);
            let gx = -top_left - 2.0 * middle_left - bottom_left
                + top_right
                + 2.0 * middle_right
                + bottom_right;
            let gy = -top_left - 2.0 * top_center - top_right
                + bottom_left
                + 2.0 * bottom_center
                + bottom_right;
            if (gx * gx + gy * gy).sqrt() >= 32.0 {
                let mut angle = gy.atan2(gx);
                if angle < 0.0 {
                    angle += std::f64::consts::TAU;
                }
                let bucket =
                    ((angle / ORIENTATION_STEP).floor() as usize).min(ORIENTATION_BINS - 1);
                counts[bucket] += 1;
                samples += 1;
            }
        }
    }
    let mut bins = [0.0_f64; ORIENTATION_BINS];
    let total = samples.max(1) as f64;
    let mut dominant = 0;
    let mut best = 0_u64;
    let mut entropy = 0.0;
    for (index, count) in counts.iter().enumerate() {
        bins[index] = *count as f64 / total;
        if *count > best {
            best = *count;
            dominant = index;
        }
        if *count > 0 {
            let probability = *count as f64 / total;
            entropy -= probability * probability.log2();
        }
    }
    OrientationSummary {
        bins,
        dominant_bin: dominant,
        sample_count: samples,
        entropy,
    }
}

#[cfg(test)]
mod tests {
    use super::orientation_summary;
    use crate::image::plane::LumaPlane;

    #[test]
    fn flat_plane_has_no_orientation_samples() {
        let plane = LumaPlane {
            width: 8,
            height: 8,
            samples: vec![20.0; 64],
        };
        let summary = orientation_summary(&plane);
        assert_eq!(summary.sample_count, 0);
        assert_eq!(summary.dominant_bin, 0);
        assert!(summary.entropy.abs() < 0.0001);
    }

    #[test]
    fn vertical_edge_populates_orientation_histogram() {
        let mut samples = vec![0.0_f32; 64];
        for y in 0..8 {
            for x in 4..8 {
                samples[y * 8 + x] = 255.0;
            }
        }
        let plane = LumaPlane {
            width: 8,
            height: 8,
            samples,
        };
        let summary = orientation_summary(&plane);
        assert!(summary.sample_count > 0);
        let total: f64 = summary.bins.iter().sum();
        assert!((total - 1.0).abs() < 0.0001);
    }
}
