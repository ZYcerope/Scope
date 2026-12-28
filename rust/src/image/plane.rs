use rayon::prelude::*;

pub const PARALLEL_THRESHOLD_PIXELS: usize = 32_768;

#[derive(Clone, Debug)]
pub struct LumaPlane {
    pub width: usize,
    pub height: usize,
    pub samples: Vec<f32>,
}

impl LumaPlane {
    pub fn from_rgb(pixels: &[u8], width: usize, height: usize) -> Self {
        let mut samples = vec![0.0_f32; width * height];
        samples
            .par_chunks_mut(width)
            .enumerate()
            .for_each(|(row_index, row)| {
                let base = row_index * width * 3;
                for (column_index, cell) in row.iter_mut().enumerate() {
                    let start = base + column_index * 3;
                    *cell = 0.2126 * f32::from(pixels[start])
                        + 0.7152 * f32::from(pixels[start + 1])
                        + 0.0722 * f32::from(pixels[start + 2]);
                }
            });
        Self {
            width,
            height,
            samples,
        }
    }

    pub fn sample(&self, x: usize, y: usize) -> f32 {
        self.samples[y * self.width + x]
    }

    pub fn row(&self, y: usize) -> &[f32] {
        let start = y * self.width;
        &self.samples[start..start + self.width]
    }

    pub fn mean(&self) -> f64 {
        if self.samples.is_empty() {
            return 0.0;
        }
        let sum: f64 = self.samples.iter().map(|value| f64::from(*value)).sum();
        sum / self.samples.len() as f64
    }

    pub fn variance(&self) -> f64 {
        let mean = self.mean();
        if self.samples.is_empty() {
            return 0.0;
        }
        let squared: f64 = self
            .samples
            .iter()
            .map(|value| {
                let delta = f64::from(*value) - mean;
                delta * delta
            })
            .sum();
        squared / self.samples.len() as f64
    }

    pub fn min_max(&self) -> (f32, f32) {
        let mut minimum = f32::INFINITY;
        let mut maximum = f32::NEG_INFINITY;
        for value in &self.samples {
            minimum = minimum.min(*value);
            maximum = maximum.max(*value);
        }
        if self.samples.is_empty() {
            (0.0, 0.0)
        } else {
            (minimum, maximum)
        }
    }

    pub fn region_mean(&self, x_start: usize, x_end: usize, y_start: usize, y_end: usize) -> f64 {
        let mut sum = 0.0;
        let mut count = 0_u64;
        for y in y_start..y_end.min(self.height) {
            let row = y * self.width;
            for x in x_start..x_end.min(self.width) {
                sum += f64::from(self.samples[row + x]);
                count += 1;
            }
        }
        if count == 0 { 0.0 } else { sum / count as f64 }
    }
}

#[cfg(test)]
mod tests {
    use super::LumaPlane;

    #[test]
    fn plane_from_uniform_rgb_has_expected_luminance() {
        let pixels = vec![128_u8; 8 * 8 * 3];
        let plane = LumaPlane::from_rgb(&pixels, 8, 8);
        assert!((plane.mean() - 128.0).abs() < 0.01);
        assert!(plane.variance() < 0.001);
        let (minimum, maximum) = plane.min_max();
        assert!((minimum - 128.0).abs() < 0.5);
        assert!((maximum - 128.0).abs() < 0.5);
    }

    #[test]
    fn region_mean_averages_the_selected_quadrant() {
        let mut pixels = vec![0_u8; 4 * 4 * 3];
        for y in 0..2 {
            for x in 0..2 {
                let index = (y * 4 + x) * 3;
                pixels[index] = 255;
                pixels[index + 1] = 255;
                pixels[index + 2] = 255;
            }
        }
        let plane = LumaPlane::from_rgb(&pixels, 4, 4);
        assert!((plane.region_mean(0, 2, 0, 2) - 255.0).abs() < 0.1);
        assert!(plane.region_mean(2, 4, 2, 4).abs() < 0.1);
    }
}
