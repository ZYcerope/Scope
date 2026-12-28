use crate::image::plane::LumaPlane;

pub fn resize_bilinear(plane: &LumaPlane, target_width: usize, target_height: usize) -> LumaPlane {
    if target_width == 0 || target_height == 0 || plane.width == 0 || plane.height == 0 {
        return LumaPlane {
            width: target_width,
            height: target_height,
            samples: vec![0.0; target_width * target_height],
        };
    }
    let scale_x = plane.width as f32 / target_width as f32;
    let scale_y = plane.height as f32 / target_height as f32;
    let mut samples = vec![0.0_f32; target_width * target_height];
    for target_y in 0..target_height {
        let source_y = ((target_y as f32 + 0.5) * scale_y - 0.5).max(0.0);
        let y0 = (source_y.floor() as usize).min(plane.height - 1);
        let y1 = (y0 + 1).min(plane.height - 1);
        let fraction_y = source_y - y0 as f32;
        for target_x in 0..target_width {
            let source_x = ((target_x as f32 + 0.5) * scale_x - 0.5).max(0.0);
            let x0 = (source_x.floor() as usize).min(plane.width - 1);
            let x1 = (x0 + 1).min(plane.width - 1);
            let fraction_x = source_x - x0 as f32;
            let top = plane.sample(x0, y0) * (1.0 - fraction_x) + plane.sample(x1, y0) * fraction_x;
            let bottom =
                plane.sample(x0, y1) * (1.0 - fraction_x) + plane.sample(x1, y1) * fraction_x;
            samples[target_y * target_width + target_x] =
                top * (1.0 - fraction_y) + bottom * fraction_y;
        }
    }
    LumaPlane {
        width: target_width,
        height: target_height,
        samples,
    }
}

pub fn downsample_block_mean(
    plane: &LumaPlane,
    target_width: usize,
    target_height: usize,
) -> LumaPlane {
    if target_width == 0
        || target_height == 0
        || plane.width < target_width
        || plane.height < target_height
    {
        return resize_bilinear(plane, target_width, target_height);
    }
    let mut samples = vec![0.0_f32; target_width * target_height];
    for target_y in 0..target_height {
        let y_start = target_y * plane.height / target_height;
        let y_end = ((target_y + 1) * plane.height / target_height).max(y_start + 1);
        for target_x in 0..target_width {
            let x_start = target_x * plane.width / target_width;
            let x_end = ((target_x + 1) * plane.width / target_width).max(x_start + 1);
            let mut sum = 0.0;
            let mut count = 0_u64;
            for y in y_start..y_end.min(plane.height) {
                for x in x_start..x_end.min(plane.width) {
                    sum += f64::from(plane.sample(x, y));
                    count += 1;
                }
            }
            samples[target_y * target_width + target_x] = if count == 0 {
                0.0
            } else {
                (sum / count as f64) as f32
            };
        }
    }
    LumaPlane {
        width: target_width,
        height: target_height,
        samples,
    }
}

#[cfg(test)]
mod tests {
    use super::{downsample_block_mean, resize_bilinear};
    use crate::image::plane::LumaPlane;

    #[test]
    fn bilinear_resize_preserves_uniform_intensity() {
        let plane = LumaPlane {
            width: 4,
            height: 4,
            samples: vec![77.0; 16],
        };
        let resized = resize_bilinear(&plane, 8, 8);
        assert_eq!(resized.samples.len(), 64);
        assert!(
            resized
                .samples
                .iter()
                .all(|value| (*value - 77.0).abs() < 0.01)
        );
    }

    #[test]
    fn block_downsample_averages_cells() {
        let mut samples = vec![0.0_f32; 16];
        for value in samples.iter_mut().take(8) {
            *value = 200.0;
        }
        let plane = LumaPlane {
            width: 4,
            height: 4,
            samples,
        };
        let reduced = downsample_block_mean(&plane, 2, 2);
        assert_eq!(reduced.width, 2);
        assert_eq!(reduced.samples.len(), 4);
        assert!((reduced.samples[0] - 200.0).abs() < 0.01);
        assert!(reduced.samples[3].abs() < 0.01);
    }
}
