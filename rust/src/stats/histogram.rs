#[derive(Clone, Debug)]
pub struct Histogram<const N: usize> {
    bins: [u64; N],
    min_value: f64,
    max_value: f64,
    count: u64,
}

impl<const N: usize> Histogram<N> {
    pub fn new(min_value: f64, max_value: f64) -> Self {
        Self {
            bins: [0; N],
            min_value,
            max_value,
            count: 0,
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
}

#[cfg(test)]
mod tests {
    use super::Histogram;

    #[test]
    fn uniform_histogram_has_maximum_entropy() {
        let mut histogram = Histogram::<256>::new(0.0, 256.0);
        for value in 0..256 {
            histogram.push(value as f64);
        }
        assert!((histogram.entropy_bits(256) - 8.0).abs() < 0.001);
    }

    #[test]
    fn histogram_clamps_out_of_range_samples() {
        let mut histogram = Histogram::<8>::new(0.0, 8.0);
        histogram.push(-100.0);
        histogram.push(100.0);
        assert!((histogram.entropy_bits(8) - 1.0).abs() < 0.001);
    }
}
