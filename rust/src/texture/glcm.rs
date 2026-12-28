use crate::image::plane::LumaPlane;

const LEVELS: usize = 16;

#[derive(Clone, Copy, Debug, Default)]
pub struct GlcmFeatures {
    pub contrast: f64,
    pub energy: f64,
    pub homogeneity: f64,
}

fn quantize(value: f32) -> usize {
    (((value.clamp(0.0, 255.0)) / 16.0).floor() as usize).min(LEVELS - 1)
}

pub fn glcm(plane: &LumaPlane, offset_x: usize, offset_y: usize) -> [[f64; LEVELS]; LEVELS] {
    let mut matrix = [[0.0_f64; LEVELS]; LEVELS];
    if plane.width <= offset_x || plane.height <= offset_y {
        return matrix;
    }
    let mut count = 0.0;
    for y in 0..plane.height - offset_y {
        for x in 0..plane.width - offset_x {
            let first = quantize(plane.sample(x, y));
            let second = quantize(plane.sample(x + offset_x, y + offset_y));
            matrix[first][second] += 1.0;
            count += 1.0;
        }
    }
    if count > 0.0 {
        for row in &mut matrix {
            for value in row {
                *value /= count;
            }
        }
    }
    matrix
}

pub fn glcm_features(matrix: &[[f64; LEVELS]; LEVELS]) -> GlcmFeatures {
    let mut contrast = 0.0;
    let mut energy = 0.0;
    let mut homogeneity = 0.0;
    for (i, row) in matrix.iter().enumerate() {
        for (j, probability) in row.iter().enumerate() {
            if *probability <= 0.0 {
                continue;
            }
            let difference = (i as f64 - j as f64).abs();
            contrast += probability * difference * difference;
            energy += probability * probability;
            homogeneity += probability / (1.0 + difference);
        }
    }
    GlcmFeatures {
        contrast,
        energy,
        homogeneity,
    }
}

pub fn texture_features(plane: &LumaPlane) -> GlcmFeatures {
    let matrix = glcm(plane, 1, 0);
    glcm_features(&matrix)
}

#[cfg(test)]
mod tests {
    use super::{glcm, glcm_features, texture_features};
    use crate::image::plane::LumaPlane;

    #[test]
    fn flat_plane_has_maximum_energy_and_zero_contrast() {
        let plane = LumaPlane {
            width: 8,
            height: 8,
            samples: vec![40.0; 64],
        };
        let features = texture_features(&plane);
        assert!(features.contrast.abs() < 0.0001);
        assert!((features.energy - 1.0).abs() < 0.0001);
        assert!(features.homogeneity > 0.99);
    }

    #[test]
    fn checkerboard_has_high_contrast() {
        let mut samples = vec![0.0_f32; 64];
        for y in 0..8 {
            for x in 0..8 {
                samples[y * 8 + x] = if (x + y) % 2 == 0 { 240.0 } else { 10.0 };
            }
        }
        let plane = LumaPlane {
            width: 8,
            height: 8,
            samples,
        };
        let matrix = glcm(&plane, 1, 0);
        let features = glcm_features(&matrix);
        assert!(features.contrast > 1.0);
        assert!(features.energy < 0.6);
    }

    #[test]
    fn glcm_of_tiny_plane_is_empty() {
        let plane = LumaPlane {
            width: 1,
            height: 1,
            samples: vec![1.0],
        };
        let matrix = glcm(&plane, 1, 0);
        assert!(
            matrix
                .iter()
                .all(|row| row.iter().all(|value| *value == 0.0))
        );
    }
}
