# Blender Render Farm Design Document

## 1. Introduction/Overview

This document outlines the architecture and design of the Blender Render Farm project. The primary goal is to create an open-source, distributed rendering system for Blender that is cheap, easy to deploy and simple for anyone to use. It aims to lower the barrier to entry for individuals or small teams needing to accelerate their Blender rendering tasks.

## 2. Goals & Non-Goals

### Goals

*   **Ease of Use:** Simple interface for submitting render jobs and retrieving results.
*   **Ease of Deployment:** Straightforward setup process for self-hosting, ideally containerized (Docker).
*   **Cost-Effectiveness:** Leverage readily available or spot compute resources where possible. Keep infrastructure complexity and cost low for self-hosted deployments.
*   **Open Source:** Fully open-source codebase to encourage community contribution and transparency.
*   **Basic Distributed Rendering:** Effectively distribute frames of an animation across available worker nodes, potentially using different compute backends.
*   **Status Monitoring:** Provide users with visibility into job progress and worker status.
*   **Extensibility:** Design with the possibility of future extension for features needed in a managed service offering (e.g., basic user management, RBAC).

### Non-Goals

*   **Complex Enterprise Features:** Not aiming for *highly complex* user management, quotas, fine-grained permissions beyond basic roles, or advanced billing/reporting found in large commercial render farm managers *initially*. The focus remains on core rendering functionality first.
*   **Absolute Peak Performance:** While aiming for efficiency, the primary focus is ease of use and cost-effectiveness over squeezing out the last percentage of performance through complex optimizations.
*   **Support for Other 3D Software:** The initial focus is solely on Blender.
*   **Complex Scene Management:** Assume users provide self-contained `.blend` files or packaged assets. Advanced dependency management is out of scope initially.
*   **Real-time Rendering:** This system focuses on offline batch rendering.

## 3. Functional Requirements

### User-Facing Features

*   **Project Management:**
    *   Create a new Project (logical container for jobs, files, etc.).
    *   View a list of Projects the user has access to.
    *   (Optional: Delete/Archive Projects).
*   **File Management:**
    *   Upload `.blend` files to a specific Project.
    *   List files within a Project.
    *   (Optional: Delete files).
*   **Job Submission & Management:**
    *   Create a new render job within a Project, associated with a specific `.blend` file.
    *   Specify job parameters:
        *   Frame range (e.g., 1-100).
        *   Output file format (e.g., PNG, EXR).
        *   Resolution (width, height).
        *   Render engine (Cycles, Eevee).
        *   Compute environment/profile (e.g., 'CPU-Optimized', 'GPU-Spot', mapping to underlying resources like AWS Batch Job Definitions).
        *   (Optional: Sampling settings, other relevant Blender render params).
    *   View a list of jobs within a Project (or across accessible projects).
    *   View the status of a specific job (Queued, Running, Completed, Failed, Cancelled).
    *   View detailed progress for a running job (e.g., number of frames completed/total, estimated time remaining if feasible).
    *   Cancel a Queued or Running job.
*   **Output Retrieval:**
    *   Download completed frames/output artifacts for a completed job.
    *   (Optional: Browse individual output frames).

### Admin-Facing Features (for managing the system/service)

*   **User Management:**
    *   Create new user accounts.
    *   Assign roles/permissions to users (e.g., 'Admin', 'User').
    *   (Optional: Suspend/delete users).
*   **Infrastructure Management:**
    *   Define/configure compute environments (linking friendly names like 'GPU-Spot' to underlying infrastructure, e.g., specific AWS Batch Compute Environments, Queues, and Job Definitions).
    *   Monitor the health/status of the overall system and worker infrastructure.

## 4. Non-Functional Requirements

*   **Scalability:** The system should be able to handle an increasing number of users, jobs, and worker nodes. Worker nodes should scale horizontally based on demand (especially relevant if using cloud services like AWS Batch).
*   **Reliability:** Jobs should be processed reliably. Failed tasks (e.g., a single frame failing) should be detected and ideally retried automatically a configurable number of times. The core application should be resilient to worker node failures.
*   **Usability:** The user interface should be intuitive and require minimal training for Blender artists. Deployment for self-hosting should be well-documented and achievable with basic technical knowledge (Docker, command line).
*   **Performance:** While not the absolute top priority, job submission should be responsive, and render times should primarily be limited by the underlying compute resources and Blender itself, not excessive system overhead. Frame distribution should be reasonably efficient.
*   **Cost-Effectiveness (Self-hosting):** Infrastructure requirements should be minimized. Default configurations should favor lower-cost options.
*   **Cost-Effectiveness (Managed Service):** Ability to leverage spot instances or other cost-saving measures in the backend (e.g., AWS Batch with Spot).
*   **Security:** Basic security measures should be in place (e.g., user authentication, authorization based on roles, protection against common web vulnerabilities). Input/output data should be isolated between users/projects if multi-tenancy becomes a feature.
*   **Maintainability:** Code should be well-structured, tested, and follow Rails conventions to facilitate future development and contributions.

## 5. High-Level Architecture

### Core Components

1.  **Web Application (Rails):** Central hub for UI/API, user/project/job management, authentication/authorization, and workflow orchestration.
2.  **Database (SQLite):** Stores application state (users, projects, file metadata, job configurations, job/frame status, compute environment details).
3.  **Background Job Processor (ActiveJob, Solid Queue):** Handles asynchronous tasks like job submission, infrastructure management, status monitoring/updates
4.  **File Storage (S3, EFS):** Stores binary data: `.blend` files (inputs), rendered frames or other artifacts.
5.  **Job Execution Backend (AWS Batch):** Manages compute resources and runs the actual render tasks based on job definitions. Jobs are executed in configurable compute environments (EC2, Fargate) running a containerized Blender environment. They fetch inputs, execute rendering, and upload outputs.
