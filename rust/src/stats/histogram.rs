#[derive(Clone, Debug)]
pub struct Histogram<const N: usize> {
    bins: [u64; N],
    min_value: f64,
    max_value: f64,
    count: u64,
    sum: f64,
    sum_squares: f64,
}

impl<const N: usize> Histogram<N> {
    pub fn new(min_value: f64, max_value: f64) -> Self {
        Self {
            bins: [0; N],
            min_value,
            max_value,
            count: 0,
            sum: 0.0,
            sum_squares: 0.0,
        }
    }

    fn bucket(&self, value: f64) -> usize {
        let width = (self.max_value - self.min_value) / N as f64;
        if width <= 0.0 {
            return 0;
        }
        let raw = ((value - self.min_value) / width).floor();
        if raw <= 0.0 {
            0
        } else if raw >= (N - 1) as f64 {
            N - 1
        } else {
            raw as usize
        }
    }

    pub fn push(&mut self, value: f64) {
        let bucket = self.bucket(value);
        self.bins[bucket] += 1;
        self.count += 1;
        self.sum += value;
        self.sum_squares += value * value;
    }

    pub fn count(&self) -> u64 {
        self.count
    }

    pub fn mean(&self) -> f64 {
        if self.count == 0 {
            0.0
        } else {
            self.sum / self.count as f64
        }
    }

    pub fn variance(&self) -> f64 {
        if self.count == 0 {
            return 0.0;
        }
        let mean = self.mean();
        (self.sum_squares / self.count as f64 - mean * mean).max(0.0)
    }

    pub fn stddev(&self) -> f64 {
        self.variance().sqrt()
    }

    pub fn bins(&self) -> &[u64; N] {
        &self.bins
    }

    pub fn normalized(&self) -> [f64; N] {
        let mut result = [0.0; N];
        if self.count == 0 {
            return result;
        }
        let total = self.count as f64;
        for (target, count) in result.iter_mut().zip(self.bins.iter()) {
            *target = *count as f64 / total;
        }
        result
    }

    pub fn entropy_bits(&self, bucket_count: usize) -> f64 {
        if self.count == 0 || bucket_count == 0 || bucket_count > N {
            return 0.0;
        }
        let total = self.count as f64;
        let mut entropy = 0.0;
        for count in self.bins.iter().take(bucket_count) {
            if *count > 0 {
                let probability = *count as f64 / total;
                entropy -= probability * probability.log2();
            }
        }
        entropy
    }

    pub fn dominant_bucket(&self) -> usize {
        let mut dominant = 0;
        let mut best = 0;
        for (index, count) in self.bins.iter().enumerate() {
            if *count > best {
                best = *count;
                dominant = index;
            }
        }
        dominant
    }

    pub fn merge(&mut self, other: &Self) {
        for (target, source) in self.bins.iter_mut().zip(other.bins.iter()) {
            *target += *source;
        }
        self.count += other.count;
        self.sum += other.sum;
        self.sum_squares += other.sum_squares;
    }
}

#[cfg(test)]
mod tests {
    use super::Histogram;

    #[test]
    fn histogram_tracks_moments_and_entropy() {
        let mut histogram = Histogram::<256>::new(0.0, 256.0);
        for value in 0..256 {
            histogram.push(value as f64);
        }
        assert_eq!(histogram.count(), 256);
        assert!((histogram.mean() - 127.5).abs() < 0.001);
        assert!((histogram.entropy_bits(256) - 8.0).abs() < 0.001);
        assert_eq!(histogram.dominant_bucket(), 0);
    }

    #[test]
    fn histogram_clamps_out_of_range_samples() {
        let mut histogram = Histogram::<8>::new(0.0, 8.0);
        histogram.push(-100.0);
        histogram.push(100.0);
        assert_eq!(histogram.bins()[0], 1);
        assert_eq!(histogram.bins()[7], 1);
    }
}
