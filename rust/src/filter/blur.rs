pub fn box_blur(samples: &[f32], width: usize, height: usize, radius: usize) -> Vec<f32> {
    if width < 3 || height < 3 || radius == 0 {
        return samples.to_vec();
    }
    let mut output = vec![0.0_f32; width * height];
    for y in 0..height {
        let y_start = y.saturating_sub(radius);
        let y_end = (y + radius + 1).min(height);
        for x in 0..width {
            let x_start = x.saturating_sub(radius);
            let x_end = (x + radius + 1).min(width);
            let mut sum = 0.0_f32;
            let mut count = 0_u32;
            for source_y in y_start..y_end {
                let row = source_y * width;
                for source_x in x_start..x_end {
                    sum += samples[row + source_x];
                    count += 1;
                }
            }
            output[y * width + x] = if count == 0 { 0.0 } else { sum / count as f32 };
        }
    }
    output
}

pub fn gaussian_blur(samples: &[f32], width: usize, height: usize, kernel: &[f32]) -> Vec<f32> {
    if width < 3 || height < 3 || kernel.is_empty() || kernel.len() % 2 == 0 {
        return samples.to_vec();
    }
    let radius = (kernel.len() / 2) as isize;
    let mut horizontal = vec![0.0_f32; width * height];
    for y in 0..height {
        let row = y * width;
        for x in 0..width {
            let mut sum = 0.0_f32;
            let mut weight_sum = 0.0_f32;
            for (index, weight) in kernel.iter().enumerate() {
                let source_x = x as isize + index as isize - radius;
                if source_x >= 0 && (source_x as usize) < width {
                    sum += weight * samples[row + source_x as usize];
                    weight_sum += weight;
                }
            }
            horizontal[row + x] = if weight_sum > 0.0 {
                sum / weight_sum
            } else {
                0.0
            };
        }
    }
    let mut output = vec![0.0_f32; width * height];
    for y in 0..height {
        for x in 0..width {
            let mut sum = 0.0_f32;
            let mut weight_sum = 0.0_f32;
            for (index, weight) in kernel.iter().enumerate() {
                let source_y = y as isize + index as isize - radius;
                if source_y >= 0 && (source_y as usize) < height {
                    sum += weight * horizontal[source_y as usize * width + x];
                    weight_sum += weight;
                }
            }
            output[y * width + x] = if weight_sum > 0.0 {
                sum / weight_sum
            } else {
                0.0
            };
        }
    }
    output
}

pub fn gaussian_kernel(radius: usize, sigma: f32) -> Vec<f32> {
    if radius == 0 || sigma <= 0.0 {
        return vec![1.0];
    }
    let length = radius * 2 + 1;
    let mut kernel = vec![0.0_f32; length];
    let denominator = 2.0 * sigma * sigma;
    let mut sum = 0.0_f32;
    for (index, value) in kernel.iter_mut().enumerate() {
        let offset = index as isize - radius as isize;
        let weight = (-(offset * offset) as f32 / denominator).exp();
        *value = weight;
        sum += weight;
    }
    if sum > 0.0 {
        for value in &mut kernel {
            *value /= sum;
        }
    }
    kernel
}

#[cfg(test)]
mod tests {
    use super::{box_blur, gaussian_blur, gaussian_kernel};

    #[test]
    fn box_blur_preserves_uniform_intensity() {
        let samples = vec![90.0_f32; 25];
        let blurred = box_blur(&samples, 5, 5, 1);
        assert!(blurred.iter().all(|value| (*value - 90.0).abs() < 0.01));
    }

    #[test]
    fn gaussian_kernel_sums_to_one() {
        let kernel = gaussian_kernel(2, 1.0);
        assert_eq!(kernel.len(), 5);
        let sum: f32 = kernel.iter().sum();
        assert!((sum - 1.0).abs() < 0.001);
    }

    #[test]
    fn gaussian_blur_reduces_isolated_spike() {
        let mut samples = vec![0.0_f32; 25];
        samples[12] = 100.0;
        let kernel = gaussian_kernel(1, 1.0);
        let blurred = gaussian_blur(&samples, 5, 5, &kernel);
        assert!(blurred[12] < 100.0);
        assert!(blurred[12] > 0.0);
        assert!(blurred[11] > 0.0);
    }
}
