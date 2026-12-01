#!/usr/bin/env bash
# Runs every test folder under exemplos/ and saves the output next to the inputs.
# Usage: ./run_tests.sh            -> runs all tests, saves expected_output.txt
#        ./run_tests.sh --check    -> compares with the saved expected_output.txt
set -u
cd "$(dirname "$0")"
check_mode=false
[ "${1:-}" = "--check" ] && check_mode=true
failures=0

run_case() {
    local dir="$1"
    local input
    for input in processes.txt files.txt string.txt; do
        if [ ! -f "$dir/$input" ]; then
            echo "SKIP  $dir (missing $input)"
            return
        fi
    done
    local output
    output=$(timeout 30 python3 main.py "$dir/processes.txt" "$dir/files.txt" "$dir/string.txt" 2>&1)
    local status=$?
    if $check_mode; then
        if [ ! -f "$dir/expected_output.txt" ]; then
            echo "MISS  $dir (no expected_output.txt; run ./run_tests.sh without --check to create it)"
            failures=$((failures + 1))
        elif [ "$output" == "$(cat "$dir/expected_output.txt")" ]; then
            echo "PASS  $dir"
        else
            echo "FAIL  $dir (output differs from expected_output.txt)"
            failures=$((failures + 1))
        fi
    else
        echo "$output" > "$dir/expected_output.txt"
        echo "RUN   $dir (exit $status) -> $dir/expected_output.txt"
    fi
    [ $status -ne 0 ] && failures=$((failures + 1))
}

run_case exemplos
for dir in exemplos/teste*/; do
    run_case "${dir%/}"
done
exit $failures
