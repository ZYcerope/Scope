pub fn hamming_distance(first: u64, second: u64) -> u32 {
    (first ^ second).count_ones()
}

pub fn parse_hex_hash(value: &str) -> Option<u64> {
    if value.len() != 16 || !value.bytes().all(|byte| byte.is_ascii_hexdigit()) {
        return None;
    }
    u64::from_str_radix(value, 16).ok()
}

pub fn hex_hamming_distance(first: &str, second: &str) -> Option<u32> {
    let first_value = parse_hex_hash(first)?;
    let second_value = parse_hex_hash(second)?;
    Some(hamming_distance(first_value, second_value))
}

#[cfg(test)]
mod tests {
    use super::{hamming_distance, hex_hamming_distance, parse_hex_hash};

    #[test]
    fn hamming_distance_counts_differing_bits() {
        assert_eq!(hamming_distance(0, 0), 0);
        assert_eq!(hamming_distance(0, u64::MAX), 64);
        assert_eq!(hamming_distance(0b1010, 0b0010), 1);
    }

    #[test]
    fn hex_hash_parsing_rejects_invalid_input() {
        assert!(parse_hex_hash("short").is_none());
        assert!(parse_hex_hash("zzzzzzzzzzzzzzzz").is_none());
        assert_eq!(parse_hex_hash("0000000000000001"), Some(1));
        assert_eq!(
            hex_hamming_distance("0000000000000000", "000000000000000f"),
            Some(4)
        );
    }
}
