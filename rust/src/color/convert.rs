#[derive(Clone, Copy, Debug)]
pub struct Rgb {
    pub red: f64,
    pub green: f64,
    pub blue: f64,
}

impl Rgb {
    pub const fn new(red: f64, green: f64, blue: f64) -> Self {
        Self { red, green, blue }
    }

    pub fn from_pixel(pixel: &[u8]) -> Self {
        Self {
            red: f64::from(pixel[0]),
            green: f64::from(pixel[1]),
            blue: f64::from(pixel[2]),
        }
    }

    pub fn luminance(self) -> f64 {
        0.2126 * self.red + 0.7152 * self.green + 0.0722 * self.blue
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

    pub fn ycbcr(self) -> (f64, f64, f64) {
        let y = 0.299 * self.red + 0.587 * self.green + 0.114 * self.blue;
        let cb = 128.0 - 0.168_736 * self.red - 0.331_264 * self.green + 0.5 * self.blue;
        let cr = 128.0 + 0.5 * self.red - 0.418_688 * self.green - 0.081_312 * self.blue;
        (y, cb, cr)
    }

    pub fn linear(self) -> Self {
        Self {
            red: srgb_to_linear(self.red / 255.0),
            green: srgb_to_linear(self.green / 255.0),
            blue: srgb_to_linear(self.blue / 255.0),
        }
    }

    pub fn relative_luminance(self) -> f64 {
        let linear = self.linear();
        0.2126 * linear.red + 0.7152 * linear.green + 0.0722 * linear.blue
    }
}

pub fn srgb_to_linear(channel: f64) -> f64 {
    let clamped = channel.clamp(0.0, 1.0);
    if clamped <= 0.040_45 {
        clamped / 12.92
    } else {
        ((clamped + 0.055) / 1.055).powf(2.4)
    }
}

pub fn contrast_ratio(first: Rgb, second: Rgb) -> f64 {
    let first_luminance = first.relative_luminance();
    let second_luminance = second.relative_luminance();
    let lighter = first_luminance.max(second_luminance);
    let darker = first_luminance.min(second_luminance);
    (lighter + 0.05) / (darker + 0.05)
}

#[cfg(test)]
mod tests {
    use super::{Rgb, contrast_ratio, srgb_to_linear};

    #[test]
    fn primary_colour_hue_angles_are_correct() {
        assert!((Rgb::new(255.0, 0.0, 0.0).hue() - 0.0).abs() < 0.01);
        assert!((Rgb::new(0.0, 255.0, 0.0).hue() - 120.0).abs() < 0.01);
        assert!((Rgb::new(0.0, 0.0, 255.0).hue() - 240.0).abs() < 0.01);
    }

    #[test]
    fn gray_has_zero_saturation_and_hue() {
        let gray = Rgb::new(80.0, 80.0, 80.0);
        assert!(gray.saturation_hsv().abs() < 0.0001);
        assert!(gray.hue().abs() < 0.0001);
        assert!(gray.ycbcr().0 > 79.0 && gray.ycbcr().0 < 81.0);
    }

    #[test]
    fn contrast_ratio_extremes_are_twenty_one() {
        let white = Rgb::new(255.0, 255.0, 255.0);
        let black = Rgb::new(0.0, 0.0, 0.0);
        assert!((contrast_ratio(white, black) - 21.0).abs() < 0.01);
        assert!((srgb_to_linear(0.0)).abs() < 0.0001);
        assert!((srgb_to_linear(1.0) - 1.0).abs() < 0.0001);
    }
}
