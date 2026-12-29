CXXFLAGS = -std=c++20 -O3 -march=native -Wall -Wextra -Icpp
HEADERS := $(wildcard cpp/*.hpp)
B := benchmarks
DRIVER := $(B)/build/fca
PY := uv run --no-project python

.PHONY: test native native-test python-test benchmark-test sanitize proof verify benchmark figures report paper
native: $(DRIVER)

build $(B)/build:
	mkdir -p $@

$(DRIVER): $(B)/measure.cpp $(HEADERS) | $(B)/build
	$(CXX) $(CXXFLAGS) $< -o $@

build/check: tests/test_native.cpp $(HEADERS) | build
	$(CXX) $(CXXFLAGS) $< -o $@

native-test: build/check
	./build/check

python-test:
	uv run --no-sync python -m unittest discover -s tests

benchmark-test:
	$(PY) -m unittest discover -s $(B) -p 'test_*.py'

test: native-test python-test benchmark-test

sanitize: | build
	$(CXX) $(CXXFLAGS) -O1 -g -fsanitize=address,undefined tests/test_native.cpp -o build/sanitize
	./build/sanitize

proof:
	cd lean && lake build && lake env lean -DwarningAsError=true Audit.lean

verify:
	cd $(B) && shasum -a 256 -c results/build-inputs.sha256 && shasum -a 256 -c results/evidence.sha256

# Keep newly measured timings separate from the published evidence.
benchmark: $(DRIVER)
	cd $(B) && $(PY) scripts/run.py confirm

figures: $(DRIVER)
	$(PY) $(B)/scripts/illustrate.py

report: figures
	$(PY) $(B)/scripts/print_report.py

paper:
	$(MAKE) -C latex_paper
