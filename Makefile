CXX = g++
CXXFLAGS = -std=c++17 -O2 -Wall -Wextra -Isrc

all: bin/traffic_cli bin/test_suite

bin:
	mkdir -p bin

bin/traffic_cli: src/traffic_engine.cpp src/traffic_engine.hpp src/json_mini.hpp src/main_cli.cpp | bin
	$(CXX) $(CXXFLAGS) src/traffic_engine.cpp src/main_cli.cpp -o bin/traffic_cli

bin/test_suite: src/traffic_engine.cpp src/traffic_engine.hpp src/json_mini.hpp tests/test_suite.cpp | bin
	$(CXX) $(CXXFLAGS) src/traffic_engine.cpp tests/test_suite.cpp -o bin/test_suite

test: bin/test_suite
	./bin/test_suite

benchmark: bin/traffic_cli
	./bin/traffic_cli --benchmark

clean:
	rm -rf bin/traffic_cli bin/test_suite

.PHONY: all test benchmark clean
