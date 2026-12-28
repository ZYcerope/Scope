use rayon::prelude::*;

use crate::stats::Moments;

const GRADIENT_BUCKET_WIDTH: f64 = 2.0;
const GRADIENT_BUCKET_COUNT: usize = 1024;
const EDGE_MAGNITUDE_THRESHOLD: f64 = 32.0;
const LOCAL_CONTRAST_BLOCK: usize = 8;

pub struct VisionMetrics {
    pub luminance_mean: f64,
    pub luminance_variance: f64,
    pub gradient_mean: f64,
    pub gradient_p95: f64,
    pub tenengrad_mean: f64,
    pub laplacian_variance: f64,
    pub edge_density: f64,
    pub colorfulness: f64,
    pub saturation_mean: f64,
    pub local_contrast: f64,
    pub exposure_balance: f64,
    pub horizontal_gradient_mean: f64,
    pub vertical_gradient_mean: f64,
}

impl VisionMetrics {
    pub fn as_tuple(&self) -> [f64; 13] {
        [
            self.luminance_mean,
            self.luminance_variance,
            self.gradient_mean,
            self.gradient_p95,
            self.tenengrad_mean,
            self.laplacian_variance,
            self.edge_density,
            self.colorfulness,
            self.saturation_mean,
            self.local_contrast,
            self.exposure_balance,
            self.horizontal_gradient_mean,
            self.vertical_gradient_mean,
        ]
    }
}

fn pixel_luminance(pixel: &[u8]) -> f32 {
    0.2126 * f32::from(pixel[0]) + 0.7152 * f32::from(pixel[1]) + 0.0722 * f32::from(pixel[2])
}

fn luminance_plane(pixels: &[u8], width: usize, height: usize) -> Vec<f32> {
    let mut plane = vec![0.0_f32; width * height];
    plane
        .par_chunks_mut(width)
        .enumerate()
        .for_each(|(row_index, row)| {
            let base = row_index * width * 3;
            for (column_index, cell) in row.iter_mut().enumerate() {
                let pixel_start = base + column_index * 3;
                *cell = pixel_luminance(&pixels[pixel_start..pixel_start + 3]);
            }
        });
    plane
}

struct GradientAccumulator {
    sum: f64,
    sum_squares: f64,
    horizontal_sum: f64,
    vertical_sum: f64,
    edge_count: u64,
    count: u64,
    histogram: Vec<u64>,
}

impl GradientAccumulator {
    fn new() -> Self {
        Self {
            sum: 0.0,
            sum_squares: 0.0,
            horizontal_sum: 0.0,
            vertical_sum: 0.0,
            edge_count: 0,
            count: 0,
            histogram: vec![0; GRADIENT_BUCKET_COUNT],
        }
    }

    fn push(&mut self, gx: f64, gy: f64) {
        let magnitude = (gx * gx + gy * gy).sqrt();
        self.sum += magnitude;
        self.sum_squares += magnitude * magnitude;
        self.horizontal_sum += gx.abs();
        self.vertical_sum += gy.abs();
        self.count += 1;
        if magnitude >= EDGE_MAGNITUDE_THRESHOLD {
            self.edge_count += 1;
        }
        let bucket = ((magnitude / GRADIENT_BUCKET_WIDTH) as usize).min(GRADIENT_BUCKET_COUNT - 1);
        self.histogram[bucket] += 1;
    }

    fn merge(mut self, other: Self) -> Self {
        self.sum += other.sum;
        self.sum_squares += other.sum_squares;
        self.horizontal_sum += other.horizontal_sum;
        self.vertical_sum += other.vertical_sum;
        self.edge_count += other.edge_count;
        self.count += other.count;
        for (target, source) in self.histogram.iter_mut().zip(other.histogram) {
            *target += source;
        }
        self
    }

    fn mean(&self) -> f64 {
        if self.count == 0 {
            0.0
        } else {
            self.sum / self.count as f64
        }
    }

    fn p95(&self) -> f64 {
        if self.count == 0 {
            return 0.0;
        }
        let target = ((self.count as f64) * 0.95).ceil() as u64;
        let mut cumulative = 0_u64;
        for (index, count) in self.histogram.iter().enumerate() {
            cumulative += *count;
            if cumulative >= target {
                return (index as f64 + 0.5) * GRADIENT_BUCKET_WIDTH;
            }
        }
        (GRADIENT_BUCKET_COUNT as f64 - 0.5) * GRADIENT_BUCKET_WIDTH
    }
}

fn gradient_statistics(luminance: &[f32], width: usize, height: usize) -> GradientAccumulator {
    if width < 3 || height < 3 {
        return GradientAccumulator::new();
    }

    (1..height - 1)
        .into_par_iter()
        .map(|y| {
            let mut accumulator = GradientAccumulator::new();
            let top = (y - 1) * width;
            let middle = y * width;
            let bottom = (y + 1) * width;
            for x in 1..width - 1 {
                let top_left = f64::from(luminance[top + x - 1]);
                let top_center = f64::from(luminance[top + x]);
                let top_right = f64::from(luminance[top + x + 1]);
                let middle_left = f64::from(luminance[middle + x - 1]);
                let middle_right = f64::from(luminance[middle + x + 1]);
                let bottom_left = f64::from(luminance[bottom + x - 1]);
                let bottom_center = f64::from(luminance[bottom + x]);
                let bottom_right = f64::from(luminance[bottom + x + 1]);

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
            accumulator
        })
        .reduce(GradientAccumulator::new, GradientAccumulator::merge)
}

fn laplacian_variance(luminance: &[f32], width: usize, height: usize) -> f64 {
    if width < 3 || height < 3 {
        return 0.0;
    }

    let moments = (1..height - 1)
        .into_par_iter()
        .map(|y| {
            let mut accumulator = Moments::default();
            let top = (y - 1) * width;
            let middle = y * width;
            let bottom = (y + 1) * width;
            for x in 1..width - 1 {
                let laplacian = f64::from(luminance[top + x])
                    + f64::from(luminance[bottom + x])
                    + f64::from(luminance[middle + x - 1])
                    + f64::from(luminance[middle + x + 1])
                    - 4.0 * f64::from(luminance[middle + x]);
                accumulator.push(laplacian);
            }
            accumulator
        })
        .reduce(Moments::default, Moments::merge);
    moments.finish().1
}

#[derive(Default)]
struct ColorAccumulator {
    rg: Moments,
    yb: Moments,
    saturation_sum: f64,
    count: u64,
}

impl ColorAccumulator {
    fn push(&mut self, red: f64, green: f64, blue: f64) {
        let rg = red - green;
        let yb = 0.5 * (red + green) - blue;
        self.rg.push(rg);
        self.yb.push(yb);
        let maximum = red.max(green).max(blue);
        let minimum = red.min(green).min(blue);
        let saturation = if maximum > 0.0 {
            (maximum - minimum) / maximum
        } else {
            0.0
        };
        self.saturation_sum += saturation;
        self.count += 1;
    }

    fn merge(mut self, other: Self) -> Self {
        self.rg = self.rg.merge(other.rg);
        self.yb = self.yb.merge(other.yb);
        self.saturation_sum += other.saturation_sum;
        self.count += other.count;
        self
    }

    fn finish(self) -> (f64, f64) {
        let (rg_mean, rg_variance) = self.rg.finish();
        let (yb_mean, yb_variance) = self.yb.finish();
        let colorfulness = (rg_variance + yb_variance).sqrt()
            + 0.3 * (rg_mean * rg_mean + yb_mean * yb_mean).sqrt();
        let saturation_mean = if self.count == 0 {
            0.0
        } else {
            self.saturation_sum / self.count as f64
        };
        (colorfulness, saturation_mean)
    }
}

fn color_statistics(pixels: &[u8], width: usize) -> (f64, f64) {
    pixels
        .par_chunks(width * 3)
        .map(|row| {
            let mut accumulator = ColorAccumulator::default();
            for pixel in row.chunks_exact(3) {
                accumulator.push(
                    f64::from(pixel[0]),
                    f64::from(pixel[1]),
                    f64::from(pixel[2]),
                );
            }
            accumulator
        })
        .reduce(ColorAccumulator::default, ColorAccumulator::merge)
        .finish()
}

fn region_mean(
    luminance: &[f32],
    width: usize,
    x_start: usize,
    x_end: usize,
    y_start: usize,
    y_end: usize,
) -> f64 {
    let mut sum = 0.0;
    let mut count = 0_u64;
    for y in y_start..y_end {
        let row = y * width;
        for x in x_start..x_end {
            sum += f64::from(luminance[row + x]);
            count += 1;
        }
    }
    if count == 0 { 0.0 } else { sum / count as f64 }
}

fn local_contrast(luminance: &[f32], width: usize, height: usize) -> f64 {
    let blocks_x = width / LOCAL_CONTRAST_BLOCK;
    let blocks_y = height / LOCAL_CONTRAST_BLOCK;
    if blocks_x == 0 || blocks_y == 0 {
        return 0.0;
    }

    let block_area = (LOCAL_CONTRAST_BLOCK * LOCAL_CONTRAST_BLOCK) as f64;
    let mut block_moments = Moments::default();
    for block_y in 0..blocks_y {
        for block_x in 0..blocks_x {
            let mut sum = 0.0;
            for y in 0..LOCAL_CONTRAST_BLOCK {
                let row =
                    (block_y * LOCAL_CONTRAST_BLOCK + y) * width + block_x * LOCAL_CONTRAST_BLOCK;
                for x in 0..LOCAL_CONTRAST_BLOCK {
                    sum += f64::from(luminance[row + x]);
                }
            }
            block_moments.push(sum / block_area);
        }
    }
    block_moments.finish().1.sqrt()
}

fn exposure_balance(luminance: &[f32], width: usize, height: usize) -> f64 {
    if width < 2 || height < 2 {
        return 1.0;
    }
    let middle_x = width / 2;
    let middle_y = height / 2;
    let quadrants = [
        region_mean(luminance, width, 0, middle_x, 0, middle_y),
        region_mean(luminance, width, middle_x, width, 0, middle_y),
        region_mean(luminance, width, 0, middle_x, middle_y, height),
        region_mean(luminance, width, middle_x, width, middle_y, height),
    ];

    let mut minimum = f64::INFINITY;
    let mut maximum = f64::NEG_INFINITY;
    for value in quadrants {
        minimum = minimum.min(value);
        maximum = maximum.max(value);
    }
    (1.0 - (maximum - minimum) / 255.0).clamp(0.0, 1.0)
}

pub fn compute_vision_metrics(pixels: &[u8], width: usize, height: usize) -> VisionMetrics {
    let luminance = luminance_plane(pixels, width, height);

    let luminance_moments = luminance
        .par_chunks(width)
        .map(|row| {
            let mut accumulator = Moments::default();
            for value in row {
                accumulator.push(f64::from(*value));
            }
            accumulator
        })
        .reduce(Moments::default, Moments::merge);
    let (luminance_mean, luminance_variance) = luminance_moments.finish();

    let gradients = gradient_statistics(&luminance, width, height);
    let gradient_count = gradients.count.max(1) as f64;
    let (colorfulness, saturation_mean) = color_statistics(pixels, width);

    VisionMetrics {
        luminance_mean,
        luminance_variance,
        gradient_mean: gradients.mean(),
        gradient_p95: gradients.p95(),
        tenengrad_mean: gradients.sum_squares / gradient_count,
        laplacian_variance: laplacian_variance(&luminance, width, height),
        edge_density: gradients.edge_count as f64 / gradient_count,
        colorfulness,
        saturation_mean,
        local_contrast: local_contrast(&luminance, width, height),
        exposure_balance: exposure_balance(&luminance, width, height),
        horizontal_gradient_mean: gradients.horizontal_sum / gradient_count,
        vertical_gradient_mean: gradients.vertical_sum / gradient_count,
    }
}

#[cfg(test)]
mod tests {
    use super::compute_vision_metrics;

    #[test]
    fn uniform_gray_image_has_zero_texture_and_balanced_exposure() {
        let pixels = vec![120_u8; 32 * 32 * 3];
        let metrics = compute_vision_metrics(&pixels, 32, 32);
        assert!((metrics.luminance_mean - 120.0).abs() < 0.01);
        assert!(metrics.luminance_variance < 0.0001);
        assert!(metrics.gradient_mean < 0.0001);
        assert!(metrics.laplacian_variance < 0.0001);
        assert!(metrics.edge_density < 0.0001);
        assert!(metrics.local_contrast < 0.0001);
        assert!((metrics.exposure_balance - 1.0).abs() < 0.0001);
        assert!(metrics.colorfulness < 0.0001);
        assert!(metrics.saturation_mean < 0.0001);
    }

    #[test]
    fn sharp_vertical_step_produces_gradient_and_laplacian_energy() {
        let mut pixels = vec![0_u8; 32 * 32 * 3];
        for y in 0..32 {
            for x in 16..32 {
                let index = (y * 32 + x) * 3;
                pixels[index] = 255;
                pixels[index + 1] = 255;
                pixels[index + 2] = 255;
            }
        }
        let metrics = compute_vision_metrics(&pixels, 32, 32);
        assert!(metrics.gradient_mean > 10.0);
        assert!(metrics.gradient_p95 > 500.0);
        assert!(metrics.laplacian_variance > 100.0);
        assert!(metrics.edge_density > 0.0);
        assert!(metrics.horizontal_gradient_mean > metrics.vertical_gradient_mean);
        assert!(metrics.exposure_balance < 0.01);
    }

    #[test]
    fn saturated_colour_block_reports_colourfulness() {
        let mut pixels = vec![0_u8; 16 * 16 * 3];
        for pixel in pixels.chunks_exact_mut(3) {
            pixel[0] = 255;
            pixel[1] = 0;
            pixel[2] = 0;
        }
        let metrics = compute_vision_metrics(&pixels, 16, 16);
        assert!(metrics.colorfulness > 50.0);
        assert!((metrics.saturation_mean - 1.0).abs() < 0.0001);
    }

    #[test]
    fn uneven_illumination_reduces_exposure_balance() {
        let mut pixels = vec![0_u8; 32 * 32 * 3];
        for y in 0..32 {
            for x in 0..32 {
                let value = if x < 16 && y < 16 { 20 } else { 220 };
                let index = (y * 32 + x) * 3;
                pixels[index] = value;
                pixels[index + 1] = value;
                pixels[index + 2] = value;
            }
        }
        let metrics = compute_vision_metrics(&pixels, 32, 32);
        assert!(metrics.exposure_balance < 0.5);
        assert!(metrics.local_contrast > 50.0);
    }
}
