#[derive(Clone, Copy, Debug)]
pub struct Rgb {
    pub red: f64,
    pub green: f64,
    pub blue: f64,
}

impl Rgb {
    pub fn from_pixel(pixel: &[u8]) -> Self {
        Self {
            red: f64::from(pixel[0]),
            green: f64::from(pixel[1]),
            blue: f64::from(pixel[2]),
        }
    }

    pub fn maximum(self) -> f64 {
        self.red.max(self.green).max(self.blue)
    }

    pub fn minimum(self) -> f64 {
        self.red.min(self.green).min(self.blue)
    }

    pub fn saturation_hsv(self) -> f64 {
        let maximum = self.maximum();
        if maximum <= 0.0 {
            0.0
        } else {
            (maximum - self.minimum()) / maximum
        }
    }

    pub fn hue(self) -> f64 {
        let maximum = self.maximum();
        let minimum = self.minimum();
        let chroma = maximum - minimum;
        if chroma <= 0.0 {
            return 0.0;
        }
        let hue = if maximum == self.red {
            ((self.green - self.blue) / chroma) % 6.0
        } else if maximum == self.green {
            (self.blue - self.red) / chroma + 2.0
        } else {
            (self.red - self.green) / chroma + 4.0
        };
        let turned = (hue * 60.0) % 360.0;
        if turned < 0.0 { turned + 360.0 } else { turned }
    }
}

#[cfg(test)]
mod tests {
    use super::Rgb;

    #[test]
    fn primary_colour_hue_angles_are_correct() {
        let red = Rgb {
            red: 255.0,
            green: 0.0,
            blue: 0.0,
        };
        let green = Rgb {
            red: 0.0,
            green: 255.0,
            blue: 0.0,
        };
        let blue = Rgb {
            red: 0.0,
            green: 0.0,
            blue: 255.0,
        };
        assert!((red.hue() - 0.0).abs() < 0.01);
        assert!((green.hue() - 120.0).abs() < 0.01);
        assert!((blue.hue() - 240.0).abs() < 0.01);
    }

    #[test]
    fn gray_has_zero_saturation_and_hue() {
        let gray = Rgb {
            red: 80.0,
            green: 80.0,
            blue: 80.0,
        };
        assert!(gray.saturation_hsv().abs() < 0.0001);
        assert!(gray.hue().abs() < 0.0001);
    }
}
