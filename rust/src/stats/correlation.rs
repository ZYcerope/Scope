use crate::stats::Moments;

#[derive(Clone, Copy, Debug)]
pub struct BivariateMoments {
    pub count: u64,
    pub mean_x: f64,
    pub mean_y: f64,
    pub covariance: f64,
    pub variance_x: f64,
    pub variance_y: f64,
}

impl Default for BivariateMoments {
    fn default() -> Self {
        Self {
            count: 0,
            mean_x: 0.0,
            mean_y: 0.0,
            covariance: 0.0,
            variance_x: 0.0,
            variance_y: 0.0,
        }
    }
}

impl BivariateMoments {
    pub fn push(&mut self, x: f64, y: f64) {
        self.count += 1;
        let delta_x = x - self.mean_x;
        let delta_y = y - self.mean_y;
        self.mean_x += delta_x / self.count as f64;
        self.mean_y += delta_y / self.count as f64;
        self.covariance += delta_x * (y - self.mean_y);
        self.variance_x += delta_x * (x - self.mean_x);
        self.variance_y += delta_y * (y - self.mean_y);
    }

    pub fn finish(self) -> (f64, f64, f64) {
        if self.count == 0 {
            return (0.0, 0.0, 0.0);
        }
        let denominator = self.count as f64;
        let var_x = (self.variance_x / denominator).max(0.0);
        let var_y = (self.variance_y / denominator).max(0.0);
        let covariance = self.covariance / denominator;
        let correlation = if var_x > 0.0 && var_y > 0.0 {
            covariance / (var_x * var_y).sqrt()
        } else {
            0.0
        };
        (correlation.clamp(-1.0, 1.0), covariance, var_x)
    }

    pub fn correlation(self) -> f64 {
        self.finish().0
    }
}

pub fn pearson(first: &[f64], second: &[f64]) -> f64 {
    let length = first.len().min(second.len());
    if length < 2 {
        return 0.0;
    }
    let mut first_moments = Moments::default();
    let mut second_moments = Moments::default();
    let mut bivariate = BivariateMoments::default();
    for (x, y) in first.iter().zip(second.iter()).take(length) {
        first_moments.push(*x);
        second_moments.push(*y);
        bivariate.push(*x, *y);
    }
    let (_, variance_x) = first_moments.finish();
    let (_, variance_y) = second_moments.finish();
    let (_, covariance, _) = bivariate.finish();
    if variance_x <= 0.0 || variance_y <= 0.0 {
        0.0
    } else {
        (covariance / (variance_x * variance_y).sqrt()).clamp(-1.0, 1.0)
    }
}

pub fn linear_regression(xs: &[f64], ys: &[f64]) -> (f64, f64) {
    let length = xs.len().min(ys.len());
    if length < 2 {
        return (0.0, 0.0);
    }
    let mut mean_x = 0.0;
    let mut mean_y = 0.0;
    let mut count = 0_u64;
    let mut cross = 0.0;
    let mut square = 0.0;
    for (x, y) in xs.iter().zip(ys.iter()).take(length) {
        count += 1;
        let delta_x = *x - mean_x;
        mean_x += delta_x / count as f64;
        let delta_y = *y - mean_y;
        mean_y += delta_y / count as f64;
        cross += delta_x * (*y - mean_y);
        square += delta_x * (*x - mean_x);
    }
    if square <= 0.0 {
        return (0.0, mean_y);
    }
    let slope = cross / square;
    let intercept = mean_y - slope * mean_x;
    (slope, intercept)
}

#[cfg(test)]
mod tests {
    use super::{BivariateMoments, linear_regression, pearson};

    #[test]
    fn perfect_linear_relationship_has_unit_correlation() {
        let xs: Vec<f64> = (0..10).map(|value| value as f64).collect();
        let ys: Vec<f64> = xs.iter().map(|value| 2.0 * value + 1.0).collect();
        assert!((pearson(&xs, &ys) - 1.0).abs() < 1e-9);
        let (slope, intercept) = linear_regression(&xs, &ys);
        assert!((slope - 2.0).abs() < 1e-9);
        assert!((intercept - 1.0).abs() < 1e-9);
    }

    #[test]
    fn constant_series_has_zero_correlation() {
        let xs = [4.0; 5];
        let ys = [1.0, 2.0, 3.0, 4.0, 5.0];
        assert!(pearson(&xs, &ys).abs() < 1e-12);
    }

    #[test]
    fn bivariate_moments_match_manual_covariance() {
        let mut moments = BivariateMoments::default();
        for (x, y) in [(1.0, 2.0), (2.0, 4.0), (3.0, 6.0)] {
            moments.push(x, y);
        }
        let (correlation, covariance, _) = moments.finish();
        assert!((correlation - 1.0).abs() < 1e-9);
        assert!((covariance - 4.0 / 3.0).abs() < 1e-9);
    }
}
