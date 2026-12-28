pub mod correlation;
pub mod histogram;
pub mod quantiles;

#[derive(Clone, Copy, Debug, Default)]
pub struct Moments {
    pub count: u64,
    pub mean: f64,
    pub squared_deviation: f64,
}

impl Moments {
    pub fn push(&mut self, value: f64) {
        self.count += 1;
        let delta = value - self.mean;
        self.mean += delta / self.count as f64;
        self.squared_deviation += delta * (value - self.mean);
    }

    pub fn merge(self, other: Self) -> Self {
        if self.count == 0 {
            return other;
        }
        if other.count == 0 {
            return self;
        }

        let count = self.count + other.count;
        let delta = other.mean - self.mean;
        let right_ratio = other.count as f64 / count as f64;
        let cross_weight = self.count as f64 * right_ratio;

        Self {
            count,
            mean: self.mean + delta * right_ratio,
            squared_deviation: self.squared_deviation
                + other.squared_deviation
                + delta * delta * cross_weight,
        }
    }

    pub fn finish(self) -> (f64, f64) {
        let variance = if self.count == 0 {
            0.0
        } else {
            (self.squared_deviation / self.count as f64).max(0.0)
        };
        (self.mean, variance)
    }
}
