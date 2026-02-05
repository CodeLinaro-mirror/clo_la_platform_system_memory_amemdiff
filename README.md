# Memory Fragmentation Analyzer Overview

## Overview

amemdiff is a host-based tool for analyzing and comparing Android memory usage
across different device configurations. Its primary goal is to provide a
consistent and automated way to measure the impact of changes like page size
(4 KB vs. 16 KB) on memory fragmentation and overall system memory health.

The tool works by connecting to two Android devices via ADB, applying a series
of device configurations, running predefined workloads (e.g., opening common
apps), and executing system probes (e.g., reading /proc/meminfo) to collect
memory data. The collected data is then saved to an output directory for
further analysis.

## Important Considerations

*   **Local Execution:** It is strongly recommended to run `amemdiff` directly
    on your local machine and not over an SSH tunnel. The tool needs to
    interactively prompt for device selection and may have issues with ADB
    device discovery when tunneled.

## Quick Start

1.  **Connect two android devices to your machine.**
    *   It's highly recommended to use a physical device.
    *   You can run an amemdiff on a single device and switch to 4/16 KB between runs but this feature is pending.

1.  **Ensure both devices are available over ADB.**
    *   Run `adb devices`.
    *   Ensure the target devices are available.

1.  **Build amemdiff.**
    From the root of the Android source tree:
    ```shell
    m amemdiff
    ```

1.  **Fetch the device socket address for each Android device.**
    *   From `adb devices`, note down the socket address. The format is `localhost:12345`.

1.  **Run amemdiff**
    From the root of the Android source tree:
    ```shell
    out/host/linux-x86/bin/amemdiff -d=d1name/localhost:12345,d2name/localhost:54321
    ```
    This run uses all default options:
    *   4 runs per device per workload.
    *   Configures the device to avoid unnecessary variance and processing.
    *   Results will be stored in `data_out/`.
        The `data_out/` directory will contain the following files after a run:
        *   `run_config.txt`: Details of the `amemdiff` run configuration.
        *   `device_4kb_details.txt`: Device details for the 4KB device.
        *   `device_16kb_details.txt`: Device details for the 16KB device.
        *   `device_4kb_SteadyStateWorkload_SystemProbeProcMeminfo.csv`: Raw /proc/meminfo data for the 4KB device during the SteadyStateWorkload.
        *   `device_4kb_SteadyStateWorkload_SystemProbeProcMeminfo_mean.csv`: Mean /proc/meminfo data for the 4KB device during the SteadyStateWorkload.
        *   `device_4kb_SteadyStateWorkload_SystemProbeProcMeminfo_mean_diff.csv`: Difference in mean /proc/meminfo data for the 4KB device during the SteadyStateWorkload.
        *   `device_4kb_SteadyStateWorkload_SystemProbeShowmap.csv`: Raw showmap data for the 4KB device during the SteadyStateWorkload.
        *   `device_4kb_SteadyStateWorkload_SystemProbeShowmap_mean.csv`: Mean showmap data for the 4KB device during the SteadyStateWorkload.
        *   `device_4kb_SteadyStateWorkload_SystemProbeShowmap_mean_diff.csv`: Difference in mean showmap data for the 4KB device during the SteadyStateWorkload.
        *   `device_16kb_SteadyStateWorkload_SystemProbeProcMeminfo.csv`: Raw /proc/meminfo data for the 16KB device during the SteadyStateWorkload.
        *   `device_16kb_SteadyStateWorkload_SystemProbeProcMeminfo_mean.csv`: Mean /proc/meminfo data for the 16KB device during the SteadyStateWorkload.
        *   `device_16kb_SteadyStateWorkload_SystemProbeProcMeminfo_mean_diff.csv`: Difference in mean /proc/meminfo data for the 16KB device during the SteadyStateWorkload.
        *   `device_16kb_SteadyStateWorkload_SystemProbeShowmap.csv`: Raw showmap data for the 16KB device during the SteadyStateWorkload.
        *   `device_16kb_SteadyStateWorkload_SystemProbeShowmap_mean.csv`: Mean showmap data for the 16KB device during the SteadyStateWorkload.
        *   `device_16kb_SteadyStateWorkload_SystemProbeShowmap_mean_diff.csv`: Difference in mean showmap data for the 16KB device during the SteadyStateWorkload.

## Architectural Overview

```mermaid
sequenceDiagram
    participant User
    participant amemdiff.py
    participant AndroidDevice
    participant RunnablePromptDeviceSocketAddress
    participant RunnableApplyDeviceConfigs
    participant RunnableDismissSetupWizard
    participant RunnableRunWorkload
    participant RunnableRunSystemProbe
    participant RunnableCalculateResultDataAcrossRuns
    participant utils_results.py

    User->>amemdiff.py: Executes amemdiff.py with args
    amemdiff.py->>amemdiff.py: Parses args and gets run_config
    amemdiff.py->>AndroidDevice: Creates AndroidDevice objects
    Note right of amemdiff.py: for device in android_devices
    amemdiff.py->>AndroidDevice: get_results(run_config)
    AndroidDevice->>RunnablePromptDeviceSocketAddress: process()
    AndroidDevice->>RunnableApplyDeviceConfigs: process()
    AndroidDevice->>RunnableDismissSetupWizard: process()
    Note right of AndroidDevice: for workload in run_config.workloads
    Note right of AndroidDevice: for run in run_config.runs_per_workload
    AndroidDevice->>RunnableRunWorkload: process()
    AndroidDevice->>RunnableRunSystemProbe: process()
    AndroidDevice->>RunnableRunWorkload: post_process()
    AndroidDevice->>RunnableCalculateResultDataAcrossRuns: process()
    AndroidDevice-->>amemdiff.py: Returns results
    amemdiff.py->>utils_results.py: write_all_results(results)
    utils_results.py-->>amemdiff.py:
    amemdiff.py-->>User: Prints execution time
```
