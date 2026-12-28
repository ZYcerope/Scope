use crate::image::plane::LumaPlane;

#[derive(Clone, Copy, Debug, Default)]
pub struct NoiseSummary {
    pub sigma: f64,
    pub residual_mean_abs: f64,
    pub quiet_ratio: f64,
    pub busy_ratio: f64,
}

pub fn noise_summary(plane: &LumaPlane) -> NoiseSummary {
    if plane.width < 3 || plane.height < 3 {
        return NoiseSummary::default();
    }
    let mut absolute_sum = 0.0;
    let mut response_sum = 0.0;
    let mut response_squares = 0.0;
    let mut quiet = 0_u64;
    let mut busy = 0_u64;
    let mut count = 0_u64;
    for y in 1..plane.height - 1 {
        let top = (y - 1) * plane.width;
        let middle = y * plane.width;
        let bottom = (y + 1) * plane.width;
        for x in 1..plane.width - 1 {
            let center = f64::from(plane.samples[middle + x]);
            let left = f64::from(plane.samples[middle + x - 1]);
            let right = f64::from(plane.samples[middle + x + 1]);
            let up = f64::from(plane.samples[top + x]);
            let down = f64::from(plane.samples[bottom + x]);
            let residual = center - 0.25 * (left + right + up + down);
            let absolute = residual.abs();
            absolute_sum += absolute;
            if absolute < 2.0 {
                quiet += 1;
            }
            if absolute >= 16.0 {
                busy += 1;
            }
            count += 1;
        }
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
            let middle_center = f64::from(plane.samples[middle + x]);
            let middle_right = f64::from(plane.samples[middle + x + 1]);
            let bottom_left = f64::from(plane.samples[bottom + x - 1]);
            let bottom_center = f64::from(plane.samples[bottom + x]);
            let bottom_right = f64::from(plane.samples[bottom + x + 1]);
            let response = top_left - 2.0 * top_center + top_right - 2.0 * middle_left
                + 4.0 * middle_center
                - 2.0 * middle_right
                + bottom_left
                - 2.0 * bottom_center
                + bottom_right;
            response_sum += response.abs();
            response_squares += response * response;
        }
    }
    if count == 0 {
        return NoiseSummary::default();
    }
    let total = count as f64;
    let mean_abs = absolute_sum / total;
    let mean_response = response_sum / total;
    let response_variance = (response_squares / total - mean_response * mean_response).max(0.0);
    let sigma = (std::f64::consts::PI / 2.0).sqrt() / 6.0
        * (mean_response + response_variance.sqrt() * 0.05);
    NoiseSummary {
        sigma,
        residual_mean_abs: mean_abs,
        quiet_ratio: quiet as f64 / total,
        busy_ratio: busy as f64 / total,
    }
}

#[cfg(test)]
mod tests {
    use super::noise_summary;
    use crate::image::plane::LumaPlane;

    #[test]
    fn flat_plane_has_zero_noise() {
        let plane = LumaPlane {
            width: 10,
            height: 10,
            samples: vec![60.0; 100],
        };
        let summary = noise_summary(&plane);
        assert!(summary.sigma.abs() < 0.0001);
        assert!(summary.residual_mean_abs.abs() < 0.0001);
        assert!((summary.quiet_ratio - 1.0).abs() < 0.0001);
    }

    #[test]
    fn noisy_plane_reports_positive_sigma() {
        let samples: Vec<f32> = (0..100)
            .map(|index| {
                let x = index % 10;
                let y = index / 10;
                if (x + y) % 2 == 0 { 40.0 } else { 200.0 }
            })
            .collect();
        let plane = LumaPlane {
            width: 10,
            height: 10,
            samples,
        };
        let summary = noise_summary(&plane);
        assert!(summary.sigma > 1.0);
        assert!(summary.residual_mean_abs > 1.0);
    }
}
