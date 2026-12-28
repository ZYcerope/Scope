use crate::stats::Moments;

#[derive(Clone, Copy, Debug)]
pub struct OpponentSample {
    pub red_green: f64,
    pub yellow_blue: f64,
}

impl OpponentSample {
    pub fn from_pixel(pixel: &[u8]) -> Self {
        let red = f64::from(pixel[0]);
        let green = f64::from(pixel[1]);
        let blue = f64::from(pixel[2]);
        Self {
            red_green: red - green,
            yellow_blue: 0.5 * (red + green) - blue,
        }
    }
}

#[derive(Clone, Copy, Default, Debug)]
pub struct OpponentMoments {
    pub red_green: Moments,
    pub yellow_blue: Moments,
}

impl OpponentMoments {
    pub fn push(&mut self, sample: OpponentSample) {
        self.red_green.push(sample.red_green);
        self.yellow_blue.push(sample.yellow_blue);
    }

    pub fn merge(self, other: Self) -> Self {
        Self {
            red_green: self.red_green.merge(other.red_green),
            yellow_blue: self.yellow_blue.merge(other.yellow_blue),
        }
    }

    pub fn finish(self) -> (f64, f64, f64, f64) {
        let (rg_mean, rg_variance) = self.red_green.finish();
        let (yb_mean, yb_variance) = self.yellow_blue.finish();
        (rg_mean, rg_variance.max(0.0), yb_mean, yb_variance.max(0.0))
    }
}

pub fn opponent_statistics(pixels: &[u8]) -> OpponentMoments {
    let mut moments = OpponentMoments::default();
    for pixel in pixels.chunks_exact(3) {
        moments.push(OpponentSample::from_pixel(pixel));
    }
    moments
}

#[cfg(test)]
mod tests {
    use super::{OpponentSample, opponent_statistics};

    #[test]
    fn gray_pixels_have_zero_opponent_channels() {
        let pixels = vec![128_u8; 30];
        let (rg_mean, rg_variance, yb_mean, yb_variance) = opponent_statistics(&pixels).finish();
        assert!(rg_mean.abs() < 0.0001);
        assert!(rg_variance.abs() < 0.0001);
        assert!(yb_mean.abs() < 0.0001);
        assert!(yb_variance.abs() < 0.0001);
    }

    #[test]
    fn red_pixel_produces_positive_red_green_opponent() {
        let sample = OpponentSample::from_pixel(&[255, 0, 0]);
        assert!((sample.red_green - 255.0).abs() < 0.0001);
        assert!((sample.yellow_blue - 127.5).abs() < 0.0001);
    }
}
