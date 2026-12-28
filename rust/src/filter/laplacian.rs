use crate::filter::kernels::LAPLACIAN;
use crate::image::plane::LumaPlane;

#[derive(Clone, Copy, Debug, Default)]
pub struct LaplacianSummary {
    pub variance: f64,
    pub mean_absolute: f64,
    pub energy: f64,
}

pub fn summarize_laplacian(plane: &LumaPlane) -> LaplacianSummary {
    if plane.width < 3 || plane.height < 3 {
        return LaplacianSummary::default();
    }
    let response = LAPLACIAN.apply(&plane.samples, plane.width, plane.height);
    let mut count = 0_u64;
    let mut mean = 0.0;
    let mut squared_deviation = 0.0;
    let mut absolute_sum = 0.0;
    let mut energy = 0.0;
    for y in 1..plane.height - 1 {
        let row = y * plane.width;
        for x in 1..plane.width - 1 {
            let value = f64::from(response[row + x]);
            count += 1;
            let delta = value - mean;
            mean += delta / count as f64;
            squared_deviation += delta * (value - mean);
            absolute_sum += value.abs();
            energy += value * value;
        }
    }
    if count == 0 {
        return LaplacianSummary::default();
    }
    let total = count as f64;
    LaplacianSummary {
        variance: (squared_deviation / total).max(0.0),
        mean_absolute: absolute_sum / total,
        energy: energy / total,
    }
}

#[cfg(test)]
mod tests {
    use super::summarize_laplacian;
    use crate::image::plane::LumaPlane;

    #[test]
    fn flat_plane_has_no_laplacian_variance() {
        let plane = LumaPlane {
            width: 8,
            height: 8,
            samples: vec![10.0; 64],
        };
        let summary = summarize_laplacian(&plane);
        assert!(summary.variance.abs() < 0.0001);
        assert!(summary.mean_absolute.abs() < 0.0001);
        assert!(summary.energy.abs() < 0.0001);
    }

    #[test]
    fn impulse_response_has_positive_energy() {
        let mut samples = vec![0.0_f32; 25];
        samples[12] = 50.0;
        let plane = LumaPlane {
            width: 5,
            height: 5,
            samples,
        };
        let summary = summarize_laplacian(&plane);
        assert!(summary.variance > 100.0);
        assert!(summary.energy > 100.0);
        assert!(summary.mean_absolute > 1.0);
    }
}
