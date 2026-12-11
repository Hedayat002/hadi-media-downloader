# Improvements and verification

| Area | Current evidence | Next check or improvement |
|---|---|---|
| Local conversion | Automated tests cover actual MP4, M4A and MP3 output from generated media | Add representative long and portrait fixtures |
| Social links | Recognized links open official export guidance. Approved source mappings feed the worker | Validate one authorized live HTTPS file end to end |
| Container deployment | Dockerfiles, Compose configuration and CI build step are included | Verify a container start, conversion and cleanup on the destination host |
| Browser compatibility | Chromium tests cover desktop, mobile layout and saving a real file | Exercise Safari and Firefox on supported devices |
| Production capacity | Local benchmark covers a two-second fixture | Measure simultaneous longer jobs, RAM, temporary disk and egress on the chosen worker host |

See [test results](../reports/04_test_results.md) and [performance measurements](../reports/05_performance.md).
