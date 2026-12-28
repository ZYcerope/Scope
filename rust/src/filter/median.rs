pub fn median_filter_3x3(samples: &[f32], width: usize, height: usize) -> Vec<f32> {
    if width < 3 || height < 3 {
        return samples.to_vec();
    }
    let mut output = samples.to_vec();
    let mut window = [0.0_f32; 9];
    for y in 1..height - 1 {
        for x in 1..width - 1 {
            let mut index = 0;
            for dy in 0..3 {
                let row = (y + dy - 1) * width;
                for dx in 0..3 {
                    window[index] = samples[row + x + dx - 1];
                    index += 1;
                }
            }
            window.sort_by(f32::total_cmp);
            output[y * width + x] = window[4];
        }
    }
    output
}

pub fn salt_and_pepper_noise_fraction(samples: &[f32], width: usize, height: usize) -> f64 {
    if width < 3 || height < 3 {
        return 0.0;
    }
    let filtered = median_filter_3x3(samples, width, height);
    let mut changed = 0_u64;
    let mut count = 0_u64;
    for y in 1..height - 1 {
        for x in 1..width - 1 {
            let index = y * width + x;
            count += 1;
            if (samples[index] - filtered[index]).abs() > 1.0 {
                changed += 1;
            }
        }
    }
    if count == 0 {
        0.0
    } else {
        changed as f64 / count as f64
    }
}

#[cfg(test)]
mod tests {
    use super::{median_filter_3x3, salt_and_pepper_noise_fraction};

    #[test]
    fn median_filter_removes_isolated_outlier() {
        let mut samples = vec![10.0_f32; 25];
        samples[12] = 250.0;
        let filtered = median_filter_3x3(&samples, 5, 5);
        assert!((filtered[12] - 10.0).abs() < 0.01);
        assert!(salt_and_pepper_noise_fraction(&samples, 5, 5) > 0.0);
    }

    #[test]
    fn median_filter_preserves_uniform_input() {
        let samples = vec![33.0_f32; 16];
        let filtered = median_filter_3x3(&samples, 4, 4);
        assert_eq!(filtered, samples);
        assert!(salt_and_pepper_noise_fraction(&samples, 4, 4).abs() < 0.0001);
    }
}
