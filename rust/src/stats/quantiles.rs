pub fn percentile_from_counts(counts: &[u64], numerator: u32, denominator: u32) -> usize {
    if counts.is_empty() || denominator == 0 {
        return 0;
    }
    let total: u64 = counts.iter().sum();
    if total == 0 {
        return 0;
    }
    let target = (u128::from(total) * u128::from(numerator) + u128::from(denominator) - 1)
        / u128::from(denominator);
    let target = target.min(u128::from(total)) as u64;
    let mut cumulative = 0_u64;
    for (index, count) in counts.iter().enumerate() {
        cumulative += *count;
        if cumulative >= target {
            return index;
        }
    }
    counts.len() - 1
}

pub fn median_from_counts(counts: &[u64]) -> usize {
    percentile_from_counts(counts, 50, 100)
}

pub fn interquartile_range(counts: &[u64]) -> (usize, usize, usize) {
    let q1 = percentile_from_counts(counts, 25, 100);
    let q2 = percentile_from_counts(counts, 50, 100);
    let q3 = percentile_from_counts(counts, 75, 100);
    (q1, q2, q3)
}

pub fn histogram_median(values: &[u8]) -> u8 {
    let mut counts = [0_u64; 256];
    for value in values {
        counts[usize::from(*value)] += 1;
    }
    median_from_counts(&counts) as u8
}

pub fn sorted_percentile(values: &mut [f64], numerator: u32, denominator: u32) -> f64 {
    if values.is_empty() || denominator == 0 {
        return 0.0;
    }
    values.sort_by(f64::total_cmp);
    let position = ((values.len() as u64 * u64::from(numerator)).div_ceil(u64::from(denominator)))
        .saturating_sub(1) as usize;
    values[position.min(values.len() - 1)]
}

#[cfg(test)]
mod tests {
    use super::{histogram_median, interquartile_range, percentile_from_counts, sorted_percentile};

    #[test]
    fn percentiles_from_uniform_counts() {
        let counts = [1_u64; 100];
        assert_eq!(percentile_from_counts(&counts, 50, 100), 49);
        assert_eq!(percentile_from_counts(&counts, 5, 100), 4);
        assert_eq!(percentile_from_counts(&counts, 95, 100), 94);
        assert_eq!(interquartile_range(&counts), (24, 49, 74));
    }

    #[test]
    fn sorted_percentile_interpolates_by_rank() {
        let mut values = [5.0, 1.0, 4.0, 2.0, 3.0];
        assert!((sorted_percentile(&mut values, 50, 100) - 3.0).abs() < 0.0001);
        assert!((sorted_percentile(&mut values, 100, 100) - 5.0).abs() < 0.0001);
    }

    #[test]
    fn median_of_split_byte_histogram() {
        let values: Vec<u8> = (0..=255).collect();
        assert_eq!(histogram_median(&values), 127);
    }
}
