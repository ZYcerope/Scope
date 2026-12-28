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

pub const LAPLACIAN: Kernel3x3 =
    Kernel3x3::new([[0.0, 1.0, 0.0], [1.0, -4.0, 1.0], [0.0, 1.0, 0.0]], 1.0);

#[cfg(test)]
mod tests {
    use super::{Kernel3x3, LAPLACIAN};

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
