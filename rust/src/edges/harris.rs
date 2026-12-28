use crate::image::plane::LumaPlane;

#[derive(Clone, Copy, Debug, Default)]
pub struct CornerSummary {
    pub corner_count: u64,
    pub corner_ratio: f64,
    pub mean_response: f64,
    pub maximum_response: f64,
}

pub fn harris_response(ixx: f64, iyy: f64, ixy: f64, kappa: f64) -> f64 {
    let determinant = ixx * iyy - ixy * ixy;
    let trace = ixx + iyy;
    determinant - kappa * trace * trace
}

pub fn corner_summary(plane: &LumaPlane) -> CornerSummary {
    if plane.width < 3 || plane.height < 3 {
        return CornerSummary::default();
    }
    let kappa = 0.04;
    let threshold = 1.0;
    let mut response_sum = 0.0;
    let mut response_count = 0_u64;
    let mut corner_count = 0_u64;
    let mut maximum = 0.0_f64;
    for y in 1..plane.height - 1 {
        let top = (y - 1) * plane.width;
        let middle = y * plane.width;
        let bottom = (y + 1) * plane.width;
        let mut ixx = 0.0;
        let mut iyy = 0.0;
        let mut ixy = 0.0;
        for x in 1..plane.width - 1 {
            let gx = f64::from(plane.samples[middle + x + 1] - plane.samples[middle + x - 1]);
            let gy = f64::from(plane.samples[bottom + x] - plane.samples[top + x]);
            ixx += gx * gx;
            iyy += gy * gy;
            ixy += gx * gy;
        }
        let count = (plane.width - 2) as f64;
        ixx /= count;
        iyy /= count;
        ixy /= count;
        let response = harris_response(ixx, iyy, ixy, kappa);
        response_sum += response;
        response_count += 1;
        if response > maximum {
            maximum = response;
        }
        if response > threshold {
            corner_count += 1;
        }
    }
    if response_count == 0 {
        return CornerSummary::default();
    }
    CornerSummary {
        corner_count,
        corner_ratio: corner_count as f64 / response_count as f64,
        mean_response: response_sum / response_count as f64,
        maximum_response: maximum,
    }
}

#[cfg(test)]
mod tests {
    use super::{corner_summary, harris_response};
    use crate::image::plane::LumaPlane;

    #[test]
    fn harris_response_is_zero_for_rank_one_structure() {
        assert!(harris_response(10.0, 0.0, 0.0, 0.04) < 0.0);
    }

    #[test]
    fn flat_plane_has_no_corners() {
        let plane = LumaPlane {
            width: 8,
            height: 8,
            samples: vec![0.5; 64],
        };
        let summary = corner_summary(&plane);
        assert_eq!(summary.corner_count, 0);
        assert!(summary.mean_response.abs() < 0.0001);
    }
}
