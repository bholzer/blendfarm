#!/usr/bin/env python3
"""
Blender rendering wrapper script for AWS Batch/ECS
Handles file I/O, GPU setup, and rendering orchestration
"""

import os
import sys
import subprocess
import json
import argparse
import boto3
from urllib.parse import urlparse

def download_from_s3(s3_url, local_path):
    """Download file from S3 to local path"""
    parsed = urlparse(s3_url)
    bucket = parsed.netloc
    key = parsed.path.lstrip('/')

    s3 = boto3.client('s3')
    print(f"Downloading {s3_url} to {local_path}")
    s3.download_file(bucket, key, local_path)

def upload_to_s3(local_path, s3_url):
    """Upload file from local path to S3"""
    parsed = urlparse(s3_url)
    bucket = parsed.netloc
    key = parsed.path.lstrip('/')

    s3 = boto3.client('s3')
    print(f"Uploading {local_path} to {s3_url}")
    s3.upload_file(local_path, bucket, key)

def render_frame(blend_file, output_path, frame=None, engine='CYCLES', format='PNG'):
    """Render a single frame or animation with Blender"""
    cmd = [
        'blender',
        '-b',  # Background mode
        blend_file,
        '-P', '/app/scripts/enable_gpu.py',  # Enable GPU
        '-E', engine,  # Render engine
        '-F', format,  # Output format
        '-o', output_path
    ]

    if frame is not None:
        cmd.extend(['-f', str(frame)])
    else:
        cmd.extend(['-a'])  # Render animation

    print(f"Running command: {' '.join(cmd)}")

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"Blender render failed with code {result.returncode}")
        print("STDOUT:", result.stdout)
        print("STDERR:", result.stderr)
        sys.exit(result.returncode)

    print("Render completed successfully")
    return result

def main():
    parser = argparse.ArgumentParser(description='Render Blender scenes with GPU support')
    parser.add_argument('--blend-file', required=True, help='Path or S3 URL to .blend file')
    parser.add_argument('--output', required=True, help='Output path or S3 URL')
    parser.add_argument('--frame', type=int, help='Specific frame to render (default: render all)')
    parser.add_argument('--engine', default='CYCLES', choices=['CYCLES', 'EEVEE'], help='Render engine')
    parser.add_argument('--format', default='PNG', help='Output format')
    parser.add_argument('--resolution-x', type=int, help='Render resolution width')
    parser.add_argument('--resolution-y', type=int, help='Render resolution height')

    # AWS Batch environment variables
    parser.add_argument('--job-name', default=os.getenv('AWS_BATCH_JOB_NAME', 'blender-render'))
    parser.add_argument('--job-id', default=os.getenv('AWS_BATCH_JOB_ID', 'unknown'))

    args = parser.parse_args()

    print(f"Starting render job: {args.job_name} ({args.job_id})")
    print(f"Blend file: {args.blend_file}")
    print(f"Output: {args.output}")

    # Determine input/output paths
    input_is_s3 = args.blend_file.startswith('s3://')
    output_is_s3 = args.output.startswith('s3://')

    # Local paths
    local_blend = '/app/input/scene.blend' if input_is_s3 else args.blend_file
    local_output_dir = '/app/output/'

    # Ensure directories exist
    os.makedirs('/app/input', exist_ok=True)
    os.makedirs('/app/output', exist_ok=True)

    # Download blend file if from S3
    if input_is_s3:
        download_from_s3(args.blend_file, local_blend)

    # Prepare output path
    if args.frame is not None:
        output_filename = f"frame_{args.frame:04d}.{args.format.lower()}"
    else:
        output_filename = f"frame_####.{args.format.lower()}"

    local_output_path = os.path.join(local_output_dir, output_filename)

    # Create Blender script for resolution override if specified
    if args.resolution_x or args.resolution_y:
        resolution_script = f"""
import bpy
scene = bpy.context.scene
if {args.resolution_x}:
    scene.render.resolution_x = {args.resolution_x}
if {args.resolution_y}:
    scene.render.resolution_y = {args.resolution_y}
"""
        with open('/app/scripts/set_resolution.py', 'w') as f:
            f.write(resolution_script)

        # Add resolution script to render command
        resolution_flag = ['-P', '/app/scripts/set_resolution.py']
    else:
        resolution_flag = []

    # Render
    try:
        render_frame(
            local_blend,
            local_output_path,
            frame=args.frame,
            engine=args.engine,
            format=args.format
        )

        # Upload results if output is S3
        if output_is_s3:
            # Handle single frame vs animation
            if args.frame is not None:
                # Single frame
                actual_output = local_output_path.replace('####', f'{args.frame:04d}')
                if os.path.exists(actual_output):
                    s3_output = args.output
                    if not s3_output.endswith(f'.{args.format.lower()}'):
                        s3_output = f"{s3_output}/frame_{args.frame:04d}.{args.format.lower()}"
                    upload_to_s3(actual_output, s3_output)
            else:
                # Animation - upload all rendered frames
                for filename in os.listdir(local_output_dir):
                    if filename.endswith(f'.{args.format.lower()}'):
                        local_file = os.path.join(local_output_dir, filename)
                        s3_file = f"{args.output}/{filename}" if args.output.endswith('/') else f"{args.output}/{filename}"
                        upload_to_s3(local_file, s3_file)

        print("Render job completed successfully")

    except Exception as e:
        print(f"Render job failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()