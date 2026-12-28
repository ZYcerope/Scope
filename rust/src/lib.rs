#![allow(dead_code)]

mod color;
mod descriptor;
mod edges;
mod filter;
mod image;
mod pipeline;
mod quality;
mod stats;
mod texture;
mod vision;

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::{PyBytes, PyTuple};
use rayon::prelude::*;

use crate::descriptor::dhash::dhash_from_rgb;
use crate::descriptor::hamming::hex_hamming_distance;
use crate::image::plane::LumaPlane;
use crate::pipeline::compute_extended_metrics;
use crate::quality::exposure::histogram_metrics;
use crate::stats::Moments;
use crate::vision::compute_vision_metrics;

const PARALLEL_THRESHOLD_BYTES: usize = 98_304;

fn pixel_luminance(pixel: &[u8]) -> f64 {
    0.2126 * f64::from(pixel[0]) + 0.7152 * f64::from(pixel[1]) + 0.0722 * f64::from(pixel[2])
}

fn calculate_serial(pixels: &[u8]) -> Moments {
    pixels
        .chunks_exact(3)
        .fold(Moments::default(), |mut state, pixel| {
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

fn validate_rgb(input: &[u8]) -> PyResult<()> {
    if input.is_empty() || input.len() % 3 != 0 {
        return Err(PyValueError::new_err(
            "RGB input must contain complete, non-empty pixel triplets.",
        ));
    }
    Ok(())
}

fn validate_dimensions(input_len: usize, width: u32, height: u32) -> PyResult<(usize, usize)> {
    if width == 0 || height == 0 {
        return Err(PyValueError::new_err(
            "Image width and height must be positive.",
        ));
    }
    let expected = (width as usize)
        .checked_mul(height as usize)
        .and_then(|pixel_count| pixel_count.checked_mul(3))
        .ok_or_else(|| PyValueError::new_err("Image dimensions overflow the RGB buffer size."))?;
    if input_len != expected {
        return Err(PyValueError::new_err(
            "RGB input length must equal width * height * 3.",
        ));
    }
    Ok((width as usize, height as usize))
}

#[pyfunction]
fn luminance_statistics(py: Python<'_>, pixels: &Bound<'_, PyBytes>) -> PyResult<(f64, f64)> {
    let input = pixels.as_bytes();
    validate_rgb(input)?;
    let owned = input.to_vec();
    Ok(py.detach(move || calculate_luminance_statistics(&owned)))
}

#[pyfunction]
fn vision_metrics(
    py: Python<'_>,
    pixels: &Bound<'_, PyBytes>,
    width: u32,
    height: u32,
) -> PyResult<Py<PyTuple>> {
    let input = pixels.as_bytes();
    validate_rgb(input)?;
    let (width, height) = validate_dimensions(input.len(), width, height)?;
    let owned = input.to_vec();
    let values = py.detach(move || compute_vision_metrics(&owned, width, height).as_tuple());
    let tuple = PyTuple::new(py, values)?;
    Ok(tuple.unbind())
}

#[pyfunction]
fn extended_metrics(
    py: Python<'_>,
    pixels: &Bound<'_, PyBytes>,
    width: u32,
    height: u32,
) -> PyResult<(Vec<f64>, String, String)> {
    let input = pixels.as_bytes();
    validate_rgb(input)?;
    let (width, height) = validate_dimensions(input.len(), width, height)?;
    let owned = input.to_vec();
    let metrics = py.detach(move || compute_extended_metrics(&owned, width, height));
    Ok((metrics.as_tuple().to_vec(), metrics.dhash, metrics.ahash))
}

#[pyfunction]
fn histogram_summary(
    py: Python<'_>,
    pixels: &Bound<'_, PyBytes>,
    width: u32,
    height: u32,
) -> PyResult<(f64, f64, f64, f64, f64, f64)> {
    let input = pixels.as_bytes();
    validate_rgb(input)?;
    let (width, height) = validate_dimensions(input.len(), width, height)?;
    let owned = input.to_vec();
    let values = py
        .detach(move || histogram_metrics(&LumaPlane::from_rgb(&owned, width, height)).as_tuple());
    Ok((
        values[0], values[1], values[2], values[3], values[4], values[5],
    ))
}

#[pyfunction]
fn perceptual_hash(
    py: Python<'_>,
    pixels: &Bound<'_, PyBytes>,
    width: u32,
    height: u32,
) -> PyResult<String> {
    let input = pixels.as_bytes();
    validate_rgb(input)?;
    let (width, height) = validate_dimensions(input.len(), width, height)?;
    let owned = input.to_vec();
    Ok(py.detach(move || dhash_from_rgb(&owned, width, height)))
}

#[pyfunction]
fn hamming_distance(first: &str, second: &str) -> PyResult<u32> {
    hex_hamming_distance(first, second)
        .ok_or_else(|| PyValueError::new_err("Perceptual hashes must contain 16 hex digits."))
}

#[pymodule]
fn scope_compute(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(luminance_statistics, module)?)?;
    module.add_function(wrap_pyfunction!(vision_metrics, module)?)?;
    module.add_function(wrap_pyfunction!(extended_metrics, module)?)?;
    module.add_function(wrap_pyfunction!(histogram_summary, module)?)?;
    module.add_function(wrap_pyfunction!(perceptual_hash, module)?)?;
    module.add_function(wrap_pyfunction!(hamming_distance, module)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::{
        calculate_luminance_statistics, calculate_parallel, calculate_serial,
        compute_vision_metrics,
    };

    #[test]
    fn uniform_white_pixels_have_zero_variance() {
        let (mean, variance) = calculate_luminance_statistics(&[255, 255, 255, 255, 255, 255]);
        assert!((mean - 255.0).abs() < 0.0001);
        assert!(variance.abs() < 0.0001);
    }

    #[test]
    fn black_and_white_pixels_have_expected_mean_and_variance() {
        let (mean, variance) = calculate_luminance_statistics(&[0, 0, 0, 255, 255, 255]);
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

    #[test]
    fn unified_vision_metrics_match_luminance_statistics() {
        let pixels: Vec<u8> = (0..4_000)
            .flat_map(|index| {
                let channel = (index % 251) as u8;
                [channel, channel / 2, 255 - channel]
            })
            .collect();
        let (mean, variance) = calculate_luminance_statistics(&pixels);
        let metrics = compute_vision_metrics(&pixels, 40, 100);
        assert!((metrics.luminance_mean - mean).abs() < 0.01);
        assert!((metrics.luminance_variance - variance).abs() < 0.01);
        assert_eq!(metrics.as_tuple().len(), 13);
    }
}
