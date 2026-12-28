use crate::stats::Moments;

#[derive(Clone, Copy, Debug, Default)]
pub struct GradientSummary {
    pub count: u64,
    pub sum: f64,
    pub sum_squares: f64,
    pub horizontal_sum: f64,
    pub vertical_sum: f64,
    pub edge_count: u64,
    pub strong_edge_count: u64,
}

impl GradientSummary {
    pub fn push(&mut self, gx: f64, gy: f64) {
        let magnitude = (gx * gx + gy * gy).sqrt();
        self.sum += magnitude;
        self.sum_squares += magnitude * magnitude;
        self.horizontal_sum += gx.abs();
        self.vertical_sum += gy.abs();
        self.count += 1;
        if magnitude >= 32.0 {
            self.edge_count += 1;
        }
        if magnitude >= 64.0 {
            self.strong_edge_count += 1;
        }
    }

    pub fn merge(mut self, other: Self) -> Self {
        self.count += other.count;
        self.sum += other.sum;
        self.sum_squares += other.sum_squares;
        self.horizontal_sum += other.horizontal_sum;
        self.vertical_sum += other.vertical_sum;
        self.edge_count += other.edge_count;
        self.strong_edge_count += other.strong_edge_count;
        self
    }

    pub fn mean(&self) -> f64 {
        if self.count == 0 {
            0.0
        } else {
            self.sum / self.count as f64
        }
    }

    pub fn tenengrad(&self) -> f64 {
        if self.count == 0 {
            0.0
        } else {
            self.sum_squares / self.count as f64
        }
    }

    pub fn edge_density(&self) -> f64 {
        if self.count == 0 {
            0.0
        } else {
            self.edge_count as f64 / self.count as f64
        }
    }

    pub fn strong_edge_density(&self) -> f64 {
        if self.count == 0 {
            0.0
        } else {
            self.strong_edge_count as f64 / self.count as f64
        }
    }

    pub fn horizontal_mean(&self) -> f64 {
        if self.count == 0 {
            0.0
        } else {
            self.horizontal_sum / self.count as f64
        }
    }

    pub fn vertical_mean(&self) -> f64 {
        if self.count == 0 {
            0.0
        } else {
            self.vertical_sum / self.count as f64
        }
    }
}

pub fn accumulate_row(plane: &[f32], width: usize, y: usize, accumulator: &mut GradientSummary) {
    let top = (y - 1) * width;
    let middle = y * width;
    let bottom = (y + 1) * width;
    for x in 1..width - 1 {
        let top_left = f64::from(plane[top + x - 1]);
        let top_center = f64::from(plane[top + x]);
        let top_right = f64::from(plane[top + x + 1]);
        let middle_left = f64::from(plane[middle + x - 1]);
        let middle_right = f64::from(plane[middle + x + 1]);
        let bottom_left = f64::from(plane[bottom + x - 1]);
        let bottom_center = f64::from(plane[bottom + x]);
        let bottom_right = f64::from(plane[bottom + x + 1]);
        let gx = -top_left - 2.0 * middle_left - bottom_left
            + top_right
            + 2.0 * middle_right
            + bottom_right;
        let gy = -top_left - 2.0 * top_center - top_right
            + bottom_left
            + 2.0 * bottom_center
            + bottom_right;
        accumulator.push(gx, gy);
    }
}

pub fn accumulate_laplacian(plane: &[f32], width: usize, y: usize, moments: &mut Moments) {
    let top = (y - 1) * width;
    let middle = y * width;
    let bottom = (y + 1) * width;
    for x in 1..width - 1 {
        let laplacian = f64::from(plane[top + x])
            + f64::from(plane[bottom + x])
            + f64::from(plane[middle + x - 1])
            + f64::from(plane[middle + x + 1])
            - 4.0 * f64::from(plane[middle + x]);
        moments.push(laplacian);
    }
}

#[cfg(test)]
mod tests {
    use super::{GradientSummary, accumulate_laplacian, accumulate_row};
    use crate::stats::Moments;

    #[test]
    fn gradient_summary_tracks_edges_and_orientation() {
        let width = 8;
        let mut plane = vec![0.0_f32; width * 8];
        for y in 0..8 {
            for x in 4..8 {
                plane[y * width + x] = 200.0;
            }
        }
        let mut summary = GradientSummary::default();
        for y in 1..7 {
            accumulate_row(&plane, width, y, &mut summary);
        }
        assert!(summary.mean() > 10.0);
        assert!(summary.edge_density() > 0.0);
        assert!(summary.horizontal_mean() > summary.vertical_mean());
        assert!(summary.tenengrad() > 100.0);
    }

    #[test]
    fn laplacian_variance_is_zero_on_flat_plane() {
        let plane = vec![50.0_f32; 36];
        let mut moments = Moments::default();
        for y in 1..5 {
            accumulate_laplacian(&plane, 6, y, &mut moments);
        }
        let (mean, variance) = moments.finish();
        assert!(mean.abs() < 0.0001);
        assert!(variance.abs() < 0.0001);
    }

    #[test]
    fn gradient_summary_merge_is_additive() {
        let mut first = GradientSummary::default();
        let mut second = GradientSummary::default();
        first.push(30.0, 0.0);
        second.push(0.0, 40.0);
        let merged = first.merge(second);
        assert_eq!(merged.count, 2);
        assert!((merged.mean() - 35.0).abs() < 0.001);
        assert_eq!(merged.edge_count, 1);
    }
}
