use crate::color::hasler::colour_summary;
use crate::descriptor::ahash::ahash_hex;
use crate::descriptor::dhash::dhash_hex;
use crate::edges::harris::corner_summary;
use crate::edges::orientation::orientation_summary;
use crate::filter::laplacian::summarize_laplacian;
use crate::image::plane::LumaPlane;
use crate::quality::blockiness::blockiness_summary;
use crate::quality::exposure::exposure_summary;
use crate::quality::noise::noise_summary;
use crate::texture::entropy::coarse_entropy;
use crate::texture::glcm::texture_features;
use crate::texture::lbp::{lbp_entropy, lbp_uniformity_ratio, uniform_lbp_histogram};

pub struct ExtendedMetrics {
    pub luminance_skewness: f64,
    pub luminance_kurtosis: f64,
    pub illumination_balance: f64,
    pub vertical_imbalance: f64,
    pub horizontal_imbalance: f64,
    pub noise_sigma: f64,
    pub noise_quiet_ratio: f64,
    pub noise_busy_ratio: f64,
    pub blockiness: f64,
    pub corner_ratio: f64,
    pub corner_maximum: f64,
    pub orientation_entropy: f64,
    pub dominant_orientation_bin: usize,
    pub lbp_entropy: f64,
    pub lbp_uniformity: f64,
    pub glcm_contrast: f64,
    pub glcm_homogeneity: f64,
    pub glcm_energy: f64,
    pub laplacian_energy: f64,
    pub chromatic_ratio: f64,
    pub hue_entropy: f64,
    pub coarse_entropy: f64,
    pub dhash: String,
    pub ahash: String,
}

impl ExtendedMetrics {
    pub fn as_tuple(&self) -> [f64; 22] {
        [
            self.luminance_skewness,
            self.luminance_kurtosis,
            self.illumination_balance,
            self.vertical_imbalance,
            self.horizontal_imbalance,
            self.noise_sigma,
            self.noise_quiet_ratio,
            self.noise_busy_ratio,
            self.blockiness,
            self.corner_ratio,
            self.corner_maximum,
            self.orientation_entropy,
            self.dominant_orientation_bin as f64,
            self.lbp_entropy,
            self.lbp_uniformity,
            self.glcm_contrast,
            self.glcm_homogeneity,
            self.glcm_energy,
            self.laplacian_energy,
            self.chromatic_ratio,
            self.hue_entropy,
            self.coarse_entropy,
        ]
    }
}

pub fn compute_extended_metrics(pixels: &[u8], width: usize, height: usize) -> ExtendedMetrics {
    let plane = LumaPlane::from_rgb(pixels, width, height);
    let exposure = exposure_summary(&plane);
    let noise = noise_summary(&plane);
    let blockiness = blockiness_summary(&plane);
    let corners = corner_summary(&plane);
    let orientation = orientation_summary(&plane);
    let lbp = uniform_lbp_histogram(&plane);
    let texture = texture_features(&plane);
    let laplacian = summarize_laplacian(&plane);
    let colour = colour_summary(pixels);
    let (entropy, _, _) = coarse_entropy(pixels);
    ExtendedMetrics {
        luminance_skewness: exposure.skewness,
        luminance_kurtosis: exposure.kurtosis,
        illumination_balance: exposure.balanced_illumination,
        vertical_imbalance: exposure.vertical_imbalance,
        horizontal_imbalance: exposure.horizontal_imbalance,
        noise_sigma: noise.sigma,
        noise_quiet_ratio: noise.quiet_ratio,
        noise_busy_ratio: noise.busy_ratio,
        blockiness: blockiness.blockiness,
        corner_ratio: corners.corner_ratio,
        corner_maximum: corners.maximum_response,
        orientation_entropy: orientation.entropy,
        dominant_orientation_bin: orientation.dominant_bin,
        lbp_entropy: lbp_entropy(&lbp),
        lbp_uniformity: lbp_uniformity_ratio(&lbp),
        glcm_contrast: texture.contrast,
        glcm_homogeneity: texture.homogeneity,
        glcm_energy: texture.energy,
        laplacian_energy: laplacian.energy,
        chromatic_ratio: colour.chromatic_ratio,
        hue_entropy: colour.hue_entropy,
        coarse_entropy: entropy,
        dhash: dhash_hex(&plane),
        ahash: ahash_hex(&plane),
    }
}

#[cfg(test)]
mod tests {
    use super::compute_extended_metrics;

    #[test]
    fn uniform_image_has_clean_extended_metrics() {
        let pixels = vec![128_u8; 32 * 32 * 3];
        let metrics = compute_extended_metrics(&pixels, 32, 32);
        assert!(metrics.luminance_skewness.abs() < 0.001);
        assert!(metrics.noise_sigma.abs() < 0.001);
        assert!((metrics.illumination_balance - 1.0).abs() < 0.001);
        assert_eq!(metrics.dhash, "0000000000000000");
        assert_eq!(metrics.as_tuple().len(), 22);
    }

    #[test]
    fn structured_image_reports_edges_texture_and_corners() {
        let mut pixels = vec![0_u8; 32 * 32 * 3];
        for y in 0..32 {
            for x in 0..32 {
                if (x / 4 + y / 4) % 2 == 0 {
                    let index = (y * 32 + x) * 3;
                    pixels[index] = 240;
                    pixels[index + 1] = 240;
                    pixels[index + 2] = 240;
                }
            }
        }
        let metrics = compute_extended_metrics(&pixels, 32, 32);
        assert!(metrics.orientation_entropy > 0.0);
        assert!(metrics.glcm_contrast > 0.0);
        assert!(metrics.laplacian_energy > 0.0);
        assert_ne!(metrics.dhash, "0000000000000000");
    }
}
