use std::io::{self, Read};

fn main() {
    let mut data = String::new();
    io::stdin().read_to_string(&mut data).unwrap();
    let mut tokens = data.split_ascii_whitespace();
    let n = tokens.next().unwrap().parse::<usize>().unwrap();
    assert!(n > 0);
    let mut a = vec![0_i64; n];
    for x in &mut a {
        *x = tokens.next().unwrap().parse().unwrap();
    }
    let (mut best, mut s) = (a[0], a[0]);
    for &x in &a[1..] {
        s = x.max(s + x);
        best = best.max(s);
    }
    println!("{}", best);
}
