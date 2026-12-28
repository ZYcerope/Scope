use crate::image::plane::LumaPlane;

pub const LBP_BIN_COUNT: usize = 59;

pub fn uniform_lbp_histogram(plane: &LumaPlane) -> [f64; LBP_BIN_COUNT] {
    let mut histogram = [0_u64; LBP_BIN_COUNT];
    let mut total = 0_u64;
    if plane.width < 3 || plane.height < 3 {
        return [0.0; LBP_BIN_COUNT];
    }
    for y in 1..plane.height - 1 {
        for x in 1..plane.width - 1 {
            let center = plane.sample(x, y);
            let neighbours = [
                plane.sample(x - 1, y - 1),
                plane.sample(x, y - 1),
                plane.sample(x + 1, y - 1),
                plane.sample(x + 1, y),
                plane.sample(x + 1, y + 1),
                plane.sample(x, y + 1),
                plane.sample(x - 1, y + 1),
                plane.sample(x - 1, y),
            ];
            let mut code = 0_u32;
            for (index, neighbour) in neighbours.iter().enumerate() {
                if *neighbour >= center {
                    code |= 1 << index;
                }
            }
            let transitions = (0..8)
                .filter(|index| {
                    let current = (code >> index) & 1;
                    let next = (code >> ((index + 1) % 8)) & 1;
                    current != next
                })
                .count();
            let bucket = if transitions <= 2 {
                neighbours.iter().filter(|value| **value >= center).count()
            } else {
                58
            };
            histogram[bucket.min(LBP_BIN_COUNT - 1)] += 1;
            total += 1;
        }
    }
    let mut normalized = [0.0; LBP_BIN_COUNT];
    if total == 0 {
        return normalized;
    }
    let scale = total as f64;
    for (target, count) in normalized.iter_mut().zip(histogram.iter()) {
        *target = *count as f64 / scale;
    }
    normalized
}

pub fn lbp_entropy(histogram: &[f64; LBP_BIN_COUNT]) -> f64 {
    let mut entropy = 0.0;
    for probability in histogram {
        if *probability > 0.0 {
            entropy -= probability * probability.log2();
        }
    }
    entropy
}

pub fn lbp_uniformity_ratio(histogram: &[f64; LBP_BIN_COUNT]) -> f64 {
    histogram.iter().take(LBP_BIN_COUNT - 1).sum()
}

#[cfg(test)]
mod tests {
    use super::{lbp_entropy, lbp_uniformity_ratio, uniform_lbp_histogram};
    use crate::image::plane::LumaPlane;

    #[test]
    fn flat_plane_has_single_lbp_bin_and_zero_entropy() {
        let plane = LumaPlane {
            width: 6,
            height: 6,
            samples: vec![50.0; 36],
        };
        let histogram = uniform_lbp_histogram(&plane);
        assert!((lbp_entropy(&histogram)).abs() < 0.0001);
        assert!((lbp_uniformity_ratio(&histogram) - 1.0).abs() < 0.0001);
    }

    #[test]
    fn tiny_plane_returns_zero_histogram() {
        let plane = LumaPlane {
            width: 2,
            height: 2,
            samples: vec![1.0; 4],
        };
        let histogram = uniform_lbp_histogram(&plane);
        assert!(histogram.iter().all(|value| value.abs() < f64::EPSILON));
    }
}
