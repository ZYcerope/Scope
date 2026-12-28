use crate::image::plane::LumaPlane;

#[derive(Clone, Copy, Debug, Default)]
pub struct BlockinessSummary {
    pub blockiness: f64,
    pub boundary_difference: f64,
    pub internal_difference: f64,
}

pub fn blockiness_summary(plane: &LumaPlane) -> BlockinessSummary {
    if plane.width < 16 || plane.height < 16 {
        return BlockinessSummary::default();
    }
    let mut boundary_sum = 0.0;
    let mut boundary_count = 0_u64;
    let mut internal_sum = 0.0;
    let mut internal_count = 0_u64;
    for y in 0..plane.height {
        let row = y * plane.width;
        for x in 1..plane.width {
            let difference =
                (f64::from(plane.samples[row + x]) - f64::from(plane.samples[row + x - 1])).abs();
            if x % 8 == 0 {
                boundary_sum += difference;
                boundary_count += 1;
            } else {
                internal_sum += difference;
                internal_count += 1;
            }
        }
    }
    for x in 0..plane.width {
        for y in 1..plane.height {
            let difference = (f64::from(plane.samples[y * plane.width + x])
                - f64::from(plane.samples[(y - 1) * plane.width + x]))
            .abs();
            if y % 8 == 0 {
                boundary_sum += difference;
                boundary_count += 1;
            } else {
                internal_sum += difference;
                internal_count += 1;
            }
        }
    }
    let boundary = if boundary_count == 0 {
        0.0
    } else {
        boundary_sum / boundary_count as f64
    };
    let internal = if internal_count == 0 {
        0.0
    } else {
        internal_sum / internal_count as f64
    };
    let blockiness = if internal > 0.0 {
        boundary / internal
    } else {
        1.0
    };
    BlockinessSummary {
        blockiness,
        boundary_difference: boundary,
        internal_difference: internal,
    }
}

#[cfg(test)]
mod tests {
    use super::blockiness_summary;
    use crate::image::plane::LumaPlane;

    #[test]
    fn flat_plane_has_unit_blockiness() {
        let plane = LumaPlane {
            width: 16,
            height: 16,
            samples: vec![20.0; 256],
        };
        let summary = blockiness_summary(&plane);
        assert!((summary.blockiness - 1.0).abs() < 0.0001);
        assert!(summary.boundary_difference.abs() < 0.0001);
    }

    #[test]
    fn block_boundaries_raise_blockiness() {
        let mut samples = vec![0.0_f32; 256];
        for y in 0..16 {
            for x in 0..16 {
                let block_offset = if (x / 8 + y / 8) % 2 == 0 { 0.0 } else { 40.0 };
                samples[y * 16 + x] = x as f32 * 0.05 + y as f32 * 0.05 + block_offset;
            }
        }
        let plane = LumaPlane {
            width: 16,
            height: 16,
            samples,
        };
        let summary = blockiness_summary(&plane);
        assert!(summary.blockiness > 1.0);
        assert!(summary.boundary_difference > 0.0);
    }
}
