#[derive(Clone, Debug)]
pub struct IntegralImage {
    width: usize,
    height: usize,
    stride: usize,
    sums: Vec<f64>,
    squared_sums: Vec<f64>,
}

impl IntegralImage {
    pub fn from_luma(samples: &[f32], width: usize, height: usize) -> Self {
        let stride = width + 1;
        let mut sums = vec![0.0_f64; stride * (height + 1)];
        let mut squared_sums = vec![0.0_f64; stride * (height + 1)];
        for y in 0..height {
            let mut row_sum = 0.0;
            let mut row_squared_sum = 0.0;
            for x in 0..width {
                let value = f64::from(samples[y * width + x]);
                row_sum += value;
                row_squared_sum += value * value;
                sums[(y + 1) * stride + x + 1] = sums[y * stride + x + 1] + row_sum;
                squared_sums[(y + 1) * stride + x + 1] =
                    squared_sums[y * stride + x + 1] + row_squared_sum;
            }
        }
        Self {
            width,
            height,
            stride,
            sums,
            squared_sums,
        }
    }

    pub fn width(&self) -> usize {
        self.width
    }

    pub fn height(&self) -> usize {
        self.height
    }

    pub fn sum_rect(&self, x: usize, y: usize, width: usize, height: usize) -> f64 {
        let x_end = (x + width).min(self.width);
        let y_end = (y + height).min(self.height);
        let x_start = x.min(x_end);
        let y_start = y.min(y_end);
        let stride = self.stride;
        self.sums[y_end * stride + x_end]
            - self.sums[y_start * stride + x_end]
            - self.sums[y_end * stride + x_start]
            + self.sums[y_start * stride + x_start]
    }

    pub fn squared_sum_rect(&self, x: usize, y: usize, width: usize, height: usize) -> f64 {
        let x_end = (x + width).min(self.width);
        let y_end = (y + height).min(self.height);
        let x_start = x.min(x_end);
        let y_start = y.min(y_end);
        let stride = self.stride;
        self.squared_sums[y_end * stride + x_end]
            - self.squared_sums[y_start * stride + x_end]
            - self.squared_sums[y_end * stride + x_start]
            + self.squared_sums[y_start * stride + x_start]
    }

    pub fn mean_rect(&self, x: usize, y: usize, width: usize, height: usize) -> f64 {
        let area = width.saturating_mul(height);
        if area == 0 {
            0.0
        } else {
            self.sum_rect(x, y, width, height) / area as f64
        }
    }

    pub fn variance_rect(&self, x: usize, y: usize, width: usize, height: usize) -> f64 {
        let area = width.saturating_mul(height);
        if area == 0 {
            return 0.0;
        }
        let mean = self.mean_rect(x, y, width, height);
        let squared_mean = self.squared_sum_rect(x, y, width, height) / area as f64;
        (squared_mean - mean * mean).max(0.0)
    }
}

#[cfg(test)]
mod tests {
    use super::IntegralImage;

    #[test]
    fn integral_image_sum_matches_direct_sum() {
        let samples: Vec<f32> = (0..64).map(|value| value as f32).collect();
        let integral = IntegralImage::from_luma(&samples, 8, 8);
        assert_eq!(integral.sum_rect(0, 0, 8, 8), 2016.0);
        assert_eq!(integral.sum_rect(1, 1, 3, 3), 162.0);
        let mean = integral.mean_rect(1, 1, 3, 3);
        assert!((mean - 18.0).abs() < 0.0001);
    }

    #[test]
    fn integral_image_variance_of_uniform_region_is_zero() {
        let samples = vec![42.0_f32; 25];
        let integral = IntegralImage::from_luma(&samples, 5, 5);
        assert!(integral.variance_rect(0, 0, 5, 5).abs() < 0.0001);
        assert!((integral.mean_rect(0, 0, 5, 5) - 42.0).abs() < 0.0001);
    }

    #[test]
    fn integral_image_handles_out_of_bounds_rectangles() {
        let samples = vec![1.0_f32; 9];
        let integral = IntegralImage::from_luma(&samples, 3, 3);
        assert_eq!(integral.sum_rect(2, 2, 10, 10), 1.0);
        assert_eq!(integral.mean_rect(0, 0, 0, 0), 0.0);
    }
}
