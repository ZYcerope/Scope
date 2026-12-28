use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::PyBytes;
use rayon::prelude::*;

const PARALLEL_THRESHOLD_BYTES: usize = 98_304;

#[derive(Clone, Copy, Default)]
struct Moments {
    count: u64,
    mean: f64,
    squared_deviation: f64,
}

impl Moments {
    fn push(&mut self, value: f64) {
        self.count += 1;
        let delta = value - self.mean;
        self.mean += delta / self.count as f64;
        self.squared_deviation += delta * (value - self.mean);
    }

    fn merge(self, other: Self) -> Self {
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

    fn finish(self) -> (f64, f64) {
        let variance = if self.count == 0 {
            0.0
        } else {
            (self.squared_deviation / self.count as f64).max(0.0)
        };
        (self.mean, variance)
    }
}

fn pixel_luminance(pixel: &[u8]) -> f64 {
    0.2126 * f64::from(pixel[0])
        + 0.7152 * f64::from(pixel[1])
        + 0.0722 * f64::from(pixel[2])
}

fn calculate_serial(pixels: &[u8]) -> Moments {
    pixels.chunks_exact(3).fold(Moments::default(), |mut state, pixel| {
        state.push(pixel_luminance(pixel));
        state
    })
}

fn calculate_parallel(pixels: &[u8]) -> Moments {
    pixels
        .par_chunks_exact(3)
        .fold(Moments::default, |mut state, pixel| {
            state.push(pixel_luminance(pixel));
            state
        })
        .reduce(Moments::default, Moments::merge)
}

fn calculate_luminance_statistics(pixels: &[u8]) -> (f64, f64) {
    let moments = if pixels.len() >= PARALLEL_THRESHOLD_BYTES {
        calculate_parallel(pixels)
    } else {
        calculate_serial(pixels)
    };
    moments.finish()
}

#[pyfunction]
fn luminance_statistics(
    py: Python<'_>,
    pixels: &Bound<'_, PyBytes>,
) -> PyResult<(f64, f64)> {
    let input = pixels.as_bytes();
    if input.is_empty() || input.len() % 3 != 0 {
        return Err(PyValueError::new_err(
            "RGB input must contain complete, non-empty pixel triplets.",
        ));
    }

    let owned = input.to_vec();
    Ok(py.detach(move || calculate_luminance_statistics(&owned)))
}

#[pymodule]
fn scope_compute(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(luminance_statistics, module)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::{calculate_luminance_statistics, calculate_parallel, calculate_serial};

    #[test]
    fn uniform_white_pixels_have_zero_variance() {
        let (mean, variance) =
            calculate_luminance_statistics(&[255, 255, 255, 255, 255, 255]);
        assert!((mean - 255.0).abs() < 0.0001);
        assert!(variance.abs() < 0.0001);
    }

    #[test]
    fn black_and_white_pixels_have_expected_mean_and_variance() {
        let (mean, variance) =
            calculate_luminance_statistics(&[0, 0, 0, 255, 255, 255]);
        assert!((mean - 127.5).abs() < 0.0001);
        assert!((variance - 16256.25).abs() < 0.01);
    }

    #[test]
    fn parallel_and_serial_reductions_agree() {
        let pixels: Vec<u8> = (0..120_000)
            .flat_map(|value| {
                let channel = (value % 256) as u8;
                [channel, channel, channel]
            })
            .collect();
        let serial = calculate_serial(&pixels).finish();
        let parallel = calculate_parallel(&pixels).finish();
        assert!((serial.0 - parallel.0).abs() < 0.0001);
        assert!((serial.1 - parallel.1).abs() < 0.001);
    }

    #[test]
    fn stable_variance_for_nearly_uniform_values() {
        let pixels: Vec<u8> = (0..100_000)
            .flat_map(|index| {
                let channel = if index % 101 == 0 { 101 } else { 100 };
                [channel, channel, channel]
            })
            .collect();
        let (_, variance) = calculate_luminance_statistics(&pixels);
        assert!(variance > 0.0);
        assert!(variance < 0.02);
    }
}
