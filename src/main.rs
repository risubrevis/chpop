mod animation;
mod terminal;

use std::process::ExitCode;
use std::sync::atomic::{AtomicBool, Ordering};

/// Global flag set by the SIGINT (Ctrl+C) handler to request graceful termination.
static TERMINATED: AtomicBool = AtomicBool::new(false);

fn main() -> ExitCode {
    // Register a Ctrl+C / SIGINT handler *before* entering raw mode.
    // In raw mode Ctrl+C is delivered as a key event, but an external
    // "kill -INT" would otherwise leave the terminal in a broken state.
    ctrlc::set_handler(|| {
        TERMINATED.store(true, Ordering::SeqCst);
    })
    .expect("Failed to set Ctrl+C handler");

    // ── Animation phase ──────────────────────────────────────────
    // The TerminalGuard enters the alternate screen, enables raw mode
    // and hides the cursor. When it is dropped the terminal is fully
    // restored, even if a panic occurs inside the animation loop.
    {
        let _guard = terminal::TerminalGuard::new();
        animation::run(&TERMINATED);
        // _guard dropped here → terminal restored
    }

    ExitCode::SUCCESS
}
