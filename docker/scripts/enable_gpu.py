#!/usr/bin/env python3
"""
GPU enablement script for Blender containers
Configures Blender to use available CUDA/OptiX GPUs for rendering
"""

import bpy
import sys
import os

def enable_cuda_devices():
    """Enable all available CUDA devices"""
    preferences = bpy.context.preferences
    cycles_prefs = preferences.addons['cycles'].preferences

    # Enable CUDA
    cycles_prefs.compute_device_type = 'CUDA'

    # Get available CUDA devices
    cycles_prefs.get_devices()

    cuda_devices = []
    for device in cycles_prefs.devices:
        if device.type == 'CUDA':
            device.use = True
            cuda_devices.append(device.name)
            print(f"Enabled CUDA device: {device.name}")

    return cuda_devices

def enable_optix_devices():
    """Enable all available OptiX devices (if supported)"""
    preferences = bpy.context.preferences
    cycles_prefs = preferences.addons['cycles'].preferences

    try:
        # Try OptiX first (better performance if available)
        cycles_prefs.compute_device_type = 'OPTIX'
        cycles_prefs.get_devices()

        optix_devices = []
        for device in cycles_prefs.devices:
            if device.type == 'OPTIX':
                device.use = True
                optix_devices.append(device.name)
                print(f"Enabled OptiX device: {device.name}")

        if optix_devices:
            return optix_devices
        else:
            # Fall back to CUDA if no OptiX devices
            print("No OptiX devices found, falling back to CUDA")
            return enable_cuda_devices()

    except Exception as e:
        print(f"OptiX not available: {e}, falling back to CUDA")
        return enable_cuda_devices()

def test_gpu_availability():
    """Test if GPUs are available and working"""
    preferences = bpy.context.preferences
    cycles_prefs = preferences.addons['cycles'].preferences

    # Test CUDA
    cycles_prefs.compute_device_type = 'CUDA'
    cycles_prefs.get_devices()

    cuda_count = sum(1 for device in cycles_prefs.devices if device.type == 'CUDA')
    print(f"Found {cuda_count} CUDA devices")

    # Test OptiX
    try:
        cycles_prefs.compute_device_type = 'OPTIX'
        cycles_prefs.get_devices()
        optix_count = sum(1 for device in cycles_prefs.devices if device.type == 'OPTIX')
        print(f"Found {optix_count} OptiX devices")
    except:
        print("OptiX not supported")

    if cuda_count == 0:
        print("WARNING: No CUDA devices found - check NVIDIA drivers and runtime")
        return False

    return True

def main():
    """Main function to configure GPU rendering"""

    # Check for test-only mode
    if '--test-only' in sys.argv:
        print("Testing GPU availability...")
        if test_gpu_availability():
            print("GPU test passed")
            sys.exit(0)
        else:
            print("GPU test failed")
            sys.exit(1)

    print("Configuring Blender for GPU rendering...")

    # Enable GPU devices (prefer OptiX, fall back to CUDA)
    enabled_devices = enable_optix_devices()

    if not enabled_devices:
        print("ERROR: No GPU devices could be enabled")
        sys.exit(1)

    print(f"Successfully enabled {len(enabled_devices)} GPU devices")

    # Set render engine to Cycles
    bpy.context.scene.render.engine = 'CYCLES'

    # Set device type for rendering
    bpy.context.scene.cycles.device = 'GPU'

    print("GPU rendering configuration complete")

if __name__ == "__main__":
    main()