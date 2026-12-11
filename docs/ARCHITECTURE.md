# Media processing architecture

Browser frontend aur worker alag services hain. Browser file seedha Python worker ko bhejta hai. Vercel par static frontend host kiya ja sakta hai.

```mermaid
flowchart TD
    UI["Browser"] --> Input{"Input type"}
    Input -->|File| Analyze["Probe uploaded media"]
    Input -->|Link| Match{"Registered source?"}
    Match -->|Yes| Fetch["Fetch approved HTTPS file"]
    Match -->|No, recognized platform| Official["Show official export options"]
    Fetch --> Analyze
    Analyze --> Choose["Choose output format"]
    Choose --> Worker["FFmpeg conversion"]
    Worker --> Verify["Probe and decode result"]
    Verify --> Save["Download via signed ticket"]
```

Har job ke source aur output private temporary directory mein hote hain. Job status aur conversion ke liye bearer token chahiye. Download ke liye short-lived ticket bhi use ho sakta hai. Cancel, expiry aur worker shutdown par cleanup hota hai. Deployment aur quotas ke liye [deployment guide](DEPLOYMENT.md) dekho.
