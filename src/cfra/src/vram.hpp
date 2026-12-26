#pragma once
#include <cuda_runtime_api.h>
#include <chrono>
#include <thread>
#include <algorithm>
#include <iostream>

// Measures the entire selected NVIDIA device, including other CUDA contexts.
class DeviceSampler {
    size_t peak = 0, samples = 0;
    cudaError_t error = cudaSuccess;
    std::jthread worker;

    void sample() {
        size_t available, total;
        error = cudaMemGetInfo(&available, &total);
        if (error == cudaSuccess) {
            peak = std::max(peak, total - available);
            ++samples;
        }
    }

public:
    void start() {
        int device;
        if (cudaGetDevice(&device) != cudaSuccess)
            throw std::runtime_error("Cannot select CUDA device for sampling");
        sample();
        if (error != cudaSuccess) throw std::runtime_error(cudaGetErrorString(error));
        worker = std::jthread([this, device](std::stop_token stop) {
            error = cudaSetDevice(device);
            while (!stop.stop_requested() && error == cudaSuccess) {
                sample();
                std::this_thread::sleep_for(std::chrono::milliseconds(5));
            }
        });
    }

    void finish() {
        worker.request_stop();
        worker.join();
        if (error == cudaSuccess) sample();
        if (error != cudaSuccess) throw std::runtime_error(cudaGetErrorString(error));
        std::cout << "DevicePeakBytes: " << peak << " Samples: " << samples << "\n";
    }
};
