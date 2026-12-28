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

use crate::image::plane::LumaPlane;
use crate::pipeline::compute_extended_metrics;
use crate::quality::exposure::histogram_metrics;
use crate::vision::compute_vision_metrics;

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

#[pymodule]
fn scope_compute(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(vision_metrics, module)?)?;
    module.add_function(wrap_pyfunction!(extended_metrics, module)?)?;
    module.add_function(wrap_pyfunction!(histogram_summary, module)?)?;
    Ok(())
}
