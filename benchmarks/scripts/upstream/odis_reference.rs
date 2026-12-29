//! Benchmark one normalized CXT supplied on stdin by casp_reference.py.
use odis::{
    algorithms::{Fcbo, NextClosure},
    traits::ConceptEnumerator,
    FormalContext,
};
use std::{env, hint::black_box, io, io::Read, time::Instant};

fn measure(method: impl ConceptEnumerator<String>, ctx: &FormalContext<String>) {
    // As in ODIS benches/concept_enumeration.rs: consume the indexed iterator.
    let run = || method.enumerate_concepts(black_box(ctx)).count();
    let count = run();
    let mut samples = [0; 5];
    for sample in &mut samples {
        let start = Instant::now();
        let observed = run();
        *sample = start.elapsed().as_nanos();
        assert_eq!(observed, count);
    }
    print!("{count}");
    for sample in samples {
        print!(" {sample}");
    }
    println!();
}

fn main() {
    let mut data = Vec::new();
    io::stdin().read_to_end(&mut data).expect("read CXT");
    let ctx = FormalContext::<String>::from(&data).expect("parse CXT");
    match env::args().nth(1).as_deref() {
        Some("ODIS-NextClosure") => measure(NextClosure, &ctx),
        Some("ODIS-FCbO") => measure(Fcbo, &ctx),
        _ => panic!("expected ODIS-NextClosure or ODIS-FCbO"),
    }
}
