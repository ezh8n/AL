use std::io::{self, BufRead};

fn pair(input: &mut impl BufRead) -> (usize, usize) {
    let mut line = String::new();
    input.read_line(&mut line).unwrap();
    let mut words = line.split_ascii_whitespace();
    (words.next().unwrap().parse().unwrap(), words.next().unwrap().parse().unwrap())
}

fn main() {
    let mut input = io::stdin().lock();
    let (n, capacity) = pair(&mut input);
    let mut best = vec![0_i64; capacity + 1];
    for _ in 0..n {
        let (weight, value) = pair(&mut input);
        for j in (weight..=capacity).rev() {
            best[j] = best[j].max(best[j - weight] + value as i64);
        }
    }
    println!("{}", best[capacity]);
}
