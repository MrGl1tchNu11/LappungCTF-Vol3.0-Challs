
use std::io::{self, Write};

const DELTA: u32 = 0x9E3779B9;

const KEY: [u32; 4] = [
    0xcafebabe,
    0x67676767,
    0xdeadbeef,
    0x76767676,
];

const SECRET: [u8; 56] = [
    0x38, 0x65, 0xb3, 0x13, 0xda, 0x89, 0x1c, 0x20,
    0x54, 0xff, 0xbc, 0x38, 0xd1, 0xd0, 0x34, 0x7a,
    0x59, 0x02, 0x3b, 0x44, 0xf5, 0xf1, 0x2d, 0x5c,
    0x63, 0x75, 0x66, 0x07, 0xbc, 0x0f, 0xff, 0xdc,
    0x34, 0x27, 0x31, 0xe2, 0x67, 0x7b, 0x64, 0x78,
    0x23, 0x05, 0xb4, 0xfd, 0xd8, 0x44, 0xca, 0x72,
    0x8c, 0xf2, 0xa5, 0x22, 0x0b, 0x33, 0xd1, 0x51,
];

const SBOX: [u8; 16] = [
    0xA, 0x5, 0xC, 0x3,
    0x7, 0xE, 0x1, 0x9,
    0xF, 0x2, 0xD, 0x0,
    0x8, 0xB, 0x4, 0x6,
];

fn read_input() -> String {
    let mut input = String::new();
    io::stdin().read_line(&mut input).unwrap();
    input.trim().to_string()
}

fn a(x: u32) -> u32 {
    let mut result = 0u32;
    for i in 0..8 {
        let nibble = ((x >> (i * 4)) & 0xF) as usize;
        result |= (SBOX[nibble] as u32) << (i * 4);
    }
    result
}

fn b(v0: &mut u32, v1: &mut u32, key: &[u32; 4]) {
    let mut sum = 0u32;
    for _ in 0..32 {
        let mix = ((*v1 << 4) ^ (*v1 >> 5)).wrapping_add(*v1);
        let mix = a(mix);

        *v0 = v0.wrapping_add(
            mix ^ sum.wrapping_add(key[(sum & 3) as usize])
        );

        sum = sum.wrapping_add(DELTA);
        let mix = ((*v0 << 4) ^ (*v0 >> 5)).wrapping_add(*v0);
        let mix = a(mix);

        *v1 = v1.wrapping_add(
            mix ^ sum.wrapping_add(key[((sum >> 11) & 3) as usize])
        );
    }
}

fn c(block: &[u8], key: &[u32; 4]) -> (u32, u32) {
    let v0 = u32::from_le_bytes(block[0..4].try_into().unwrap());
    let v1 = u32::from_le_bytes(block[4..8].try_into().unwrap());
    let mut left = v0;
    let mut right = v1;

    b(&mut left, &mut right, key);
    (left, right)
}

fn main() {
    print!("flag> ");
    io::stdout().flush().unwrap();

    let flag = read_input();
    if !flag.starts_with("LappungCTF{") || !flag.ends_with("}") {
        println!("Wrong!");
        return;
    }

    let bytes = flag.as_bytes();
    if bytes.len() % 8 != 0 {
        println!("Wrong!");
        return;
    }

    let mut encrypted = Vec::new();
    for chunk in bytes.chunks_exact(8) {
        let (v0, v1) = c(chunk, &KEY);

        encrypted.extend_from_slice(&v0.to_le_bytes());
        encrypted.extend_from_slice(&v1.to_le_bytes());
    }

    if encrypted == SECRET {
        println!("correct!")
    } else {
        println!("nope.")
    }
}
