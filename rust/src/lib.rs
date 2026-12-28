use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use rayon::prelude::*;

fn calculate_luminance_statistics(pixels: &[u8]) -> (f64, f64) {
    let (sum, squared_sum, count) = pixels
        .par_chunks_exact(3)
        .map(|pixel| {
            let luminance = 0.2126 * f64::from(pixel[0])
                + 0.7152 * f64::from(pixel[1])
                + 0.0722 * f64::from(pixel[2]);
            (luminance, luminance * luminance, 1_u64)
        })
        .reduce(
            || (0.0, 0.0, 0_u64),
            |left, right| {
                (
                    left.0 + right.0,
                    left.1 + right.1,
                    left.2 + right.2,
                )
            },
        );

    let sample_count = count as f64;
    let mean = sum / sample_count;
    let variance = ((squared_sum / sample_count) - mean * mean).max(0.0);
    (mean, variance)
}

#[pyfunction]
fn luminance_statistics(pixels: Vec<u8>) -> PyResult<(f64, f64)> {
    if pixels.is_empty() || pixels.len() % 3 != 0 {
        return Err(PyValueError::new_err(
            "RGB input must contain complete, non-empty pixel triplets.",
        ));
    }

    Ok(calculate_luminance_statistics(&pixels))
}

#[pymodule]
fn nailscope_compute(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(luminance_statistics, module)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::calculate_luminance_statistics;

    #[test]
    fn uniform_white_pixels_have_zero_variance() {
        let (mean, variance) = calculate_luminance_statistics(&[255, 255, 255, 255, 255, 255]);
        assert!((mean - 255.0).abs() < 0.0001);
        assert!(variance.abs() < 0.0001);
    }

    #[test]
    fn black_and_white_pixels_have_expected_mean() {
        let (mean, variance) = calculate_luminance_statistics(&[0, 0, 0, 255, 255, 255]);
        assert!((mean - 127.5).abs() < 0.0001);
        assert!(variance > 0.0);
    }
}
