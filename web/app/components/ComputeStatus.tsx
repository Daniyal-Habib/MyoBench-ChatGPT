"use client";
import { Cpu } from "lucide-react";
import { Box, Facts, useApp } from "../lib";

export function ComputeIndicator() {
  const {
    go,
    settings: { compute },
  } = useApp();
  return (
    <button
      className="plain compute-indicator"
      title="Automatic device for optional profiling. Scientific calculations use CPU float64."
      onClick={() => go("Settings")}
    >
      <Cpu />
      Profiler · {compute.device.toUpperCase()}
    </button>
  );
}

export function ComputeStatus() {
  const {
    settings: { compute },
  } = useApp();
  const availability = (available: boolean) =>
    available ? "Available" : "Unavailable";
  return (
    <Box
      title="Compute backend"
      tools={
        <span className="badge">Profiler · {compute.device.toUpperCase()}</span>
      }
    >
      <p>
        Scientific calculations always run on the CPU using 64-bit floating
        point (float64). Automatic device selection applies only to the optional
        software profiler.
      </p>
      <Facts
        data={{
          CUDA: availability(compute.cuda_available),
          MPS: availability(compute.mps_available),
          PyTorch: availability(compute.torch_available),
        }}
      />
      {compute.fallback_reason && <small>{compute.fallback_reason}</small>}
    </Box>
  );
}
