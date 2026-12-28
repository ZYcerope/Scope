#[derive(Clone, Copy, Debug)]
pub struct Kernel3x3 {
    pub weights: [[f32; 3]; 3],
    pub divisor: f32,
}

impl Kernel3x3 {
    pub const fn new(weights: [[f32; 3]; 3], divisor: f32) -> Self {
        Self { weights, divisor }
    }

    pub fn apply(&self, plane: &[f32], width: usize, height: usize) -> Vec<f32> {
        if width < 3 || height < 3 {
            return vec![0.0; width * height];
        }
        let mut output = vec![0.0_f32; width * height];
        let divisor = if self.divisor == 0.0 {
            1.0
        } else {
            self.divisor
        };
        for y in 1..height - 1 {
            for x in 1..width - 1 {
                let mut sum = 0.0_f32;
                for (kernel_y, row) in self.weights.iter().enumerate() {
                    let source_row = (y + kernel_y - 1) * width;
                    for (kernel_x, weight) in row.iter().enumerate() {
                        sum += weight * plane[source_row + x + kernel_x - 1];
                    }
                }
                output[y * width + x] = sum / divisor;
            }
        }
        output
    }
}

pub const SOBEL_X: Kernel3x3 =
    Kernel3x3::new([[-1.0, 0.0, 1.0], [-2.0, 0.0, 2.0], [-1.0, 0.0, 1.0]], 1.0);

pub const SOBEL_Y: Kernel3x3 =
    Kernel3x3::new([[-1.0, -2.0, -1.0], [0.0, 0.0, 0.0], [1.0, 2.0, 1.0]], 1.0);

pub const SCHARR_X: Kernel3x3 = Kernel3x3::new(
    [[-3.0, 0.0, 3.0], [-10.0, 0.0, 10.0], [-3.0, 0.0, 3.0]],
    1.0,
);

pub const SCHARR_Y: Kernel3x3 = Kernel3x3::new(
    [[-3.0, -10.0, -3.0], [0.0, 0.0, 0.0], [3.0, 10.0, 3.0]],
    1.0,
);

pub const LAPLACIAN: Kernel3x3 =
    Kernel3x3::new([[0.0, 1.0, 0.0], [1.0, -4.0, 1.0], [0.0, 1.0, 0.0]], 1.0);

pub const SHARPEN: Kernel3x3 =
    Kernel3x3::new([[0.0, -1.0, 0.0], [-1.0, 5.0, -1.0], [0.0, -1.0, 0.0]], 1.0);

pub const BOX_BLUR: Kernel3x3 =
    Kernel3x3::new([[1.0, 1.0, 1.0], [1.0, 1.0, 1.0], [1.0, 1.0, 1.0]], 9.0);

#[cfg(test)]
mod tests {
    use super::{BOX_BLUR, Kernel3x3, LAPLACIAN, SOBEL_X};

    #[test]
    fn sobel_x_responds_to_vertical_step() {
        let mut plane = vec![0.0_f32; 25];
        for y in 0..5 {
            for x in 2..5 {
                plane[y * 5 + x] = 100.0;
            }
        }
        let response = SOBEL_X.apply(&plane, 5, 5);
        assert!(response[2 * 5 + 1].abs() > 0.0);
        assert!(response[2 * 5 + 2].abs() > 0.0);
        assert!(response[0].abs() < f32::EPSILON);
    }

    #[test]
    fn box_blur_preserves_average_of_uniform_plane() {
        let plane = vec![80.0_f32; 16];
        let blurred = BOX_BLUR.apply(&plane, 4, 4);
        assert!((blurred[5] - 80.0).abs() < 0.01);
    }

    #[test]
    fn laplacian_responds_to_impulse() {
        let mut plane = vec![0.0_f32; 9];
        plane[4] = 10.0;
        let response = LAPLACIAN.apply(&plane, 3, 3);
        assert!((response[4] + 40.0).abs() < 0.01);
    }

    #[test]
    fn custom_kernel_ignores_borders() {
        let kernel = Kernel3x3::new([[1.0; 3]; 3], 9.0);
        let plane = vec![1.0_f32; 9];
        let response = kernel.apply(&plane, 3, 3);
        assert!((response[4] - 1.0).abs() < 0.001);
        assert!(response[0].abs() < f32::EPSILON);
    }
}
