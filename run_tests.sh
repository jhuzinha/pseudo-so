#!/usr/bin/env bash
# Runs every test folder under exemplos/ and saves the output next to the inputs.
# Usage: ./run_tests.sh            -> runs all tests, saves output.txt
#        ./run_tests.sh --check    -> compares with the saved expected_output.txt
set -u
cd "$(dirname "$0")"
check_mode=false
[ "${1:-}" = "--check" ] && check_mode=true
failures=0

run_case() {
    local dir="$1"
    local output
    output=$(timeout 30 python3 despachante.py "$dir/processes.txt" "$dir/files.txt" "$dir/string.txt" 2>&1)
    local status=$?
    if $check_mode && [ -f "$dir/expected_output.txt" ]; then
        if [ "$output" == "$(cat "$dir/expected_output.txt")" ]; then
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
