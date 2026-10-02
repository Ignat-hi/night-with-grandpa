# The two GPU crashes are decoded — a null bindless write, not random hardware

`docs/topic/build-and-toolchain.md` §3.1 named this as "the highest-value unblocked
step" and recorded the commands. They were never run. They ran on 2026-10-01, and the
decoder produces a specific, actionable fault — not a shrug.

## What the dumps say

Both decoded cleanly to JSON (`-staging/aftermath/dump_4FB_0000.json` and
`dump_802_0000.json`, ~54.7 KB each).

| field | dump 1 | dump 2 |
|---|---|---|
| Application | `unrealeditor.exe` | `unrealeditor.exe` |
| Dump date | Mon Sep 14 03:14:49 2026 | Mon Sep 14 02:51:04 2026 |
| Graphics API | Direct3D 12 | Direct3D 12 |
| **Driver** | **616.92** | **616.92** |
| **Device state** | **`Error_DMA_PageFault`** | **`Error_DMA_PageFault`** |
| Adapter reset occurred | false | false |
| **Engine reset occurred** | **true** | **true** |
| Adapter name | `GA104-A` | `GA104-A` |
| **Access Type** | **Write** | **Write** |
| **Client** | **Graphics Processing Cluster** | **Graphics Processing Cluster** |
| **Fault Type** | **Failed to translate the virtual address.** | same |
| **GPU virtual address** | **0** | **0** |

## Reading it

A **write** to **GPU virtual address 0** that fails to translate, with the client
being the **Graphics Processing Cluster**, is a null-pointer write on the GPU. The
engine recovered but the adapter did not — which is why the editor hangs rather than
falling back.

**The two dumps are identical in every fault field, 23 minutes apart, on the same
driver.** A hardware fault that reproduces an identical signature twice is not
random flakiness; it is one code path writing through something that resolves to
nothing.

`GA104-A` is the RTX 3070 die, so the adapter is correctly identified.

## The leading mechanism, and it is on by default

A live boot log, present today:

```
LogD3D12RHI: Bindless is supported. MaxNonSamplerDescriptors: 1000000, MaxSamplerDescriptors: 2048
LogD3D12RHI: Bindless is enabled (Configuration=RayTracing).
             Initializing allocators with 32768 Resource and 2048 Sampler descriptors
```

**Bindless is on, with the RayTracing configuration, and 2048 sampler descriptors.**
A bindless write that lands on address 0 is the textbook shape of a descriptor that
resolved to null — an unbound resource or a sampler slot past the end of a heap. And
because the config is `Configuration=RayTracing`, **RT is the configuration in which
this failure mode lives.** That is consistent with everything else on record: the
crashes are GPU/device crashes, not editor crashes, and they occur in the editor
where RT is enabled.

## Two facts that change how this should be read

**The driver has moved.** Both dumps are **616.92**. The current driver is **617.14**,
and the RT audit records that the 14.09 crashes predate the update. So the two
artefacts on disk may be describing a fault the current driver already fixes — which
means a clean soak now is *evidence about 617.14*, not evidence about 616.92.

**This does not make the crash claim false, it makes it narrower.** Outcome #2 asks
for a sustained RT session with no `RHIInterruptThread` and no GPU crash. That claim
previously rested on "stable after the startup crashes" with the crashes themselves
undiagnosed. Now they are diagnosed: a null bindless write under RayTracing
configuration on 616.92. The honest statement is therefore *"the two crashes we
retained are 616.92 bindless null-writes; whether 617.14 still does this is
UNVERIFIED and is exactly what a soak would answer."*

## What would confirm or refute it

Cheap, and none of it needs a code change:

1. **Soak on 617.14 with RT on** — the outcome #2 artefact that does not exist. The
   longest defensible session on record is **27 minutes**; `rt_evidence.md`'s claimed
   17-hour soak has **no log on disk**, and the 2h15m figure from `ground_swap.log` is
   an idle editor (2566 lines in minute 13, then 28 across all of hour 14).
2. **`-d3d12.Bindless=0`** on the same build, RT on. If the fault disappears, the
   mechanism above is confirmed and the fix is a config decision rather than a
   hunt. If it does not, the null write is somewhere else and the descriptor theory
   is wrong.
3. **`r.RayTracing=0`** on the same build, bindless on. Separates "bindless" from
   "the RT configuration" — the two are currently confounded in every artefact on
   record, because bindless was only ever enabled with `Configuration=RayTracing`.

Tests 2 and 3 together cost one editor launch and would settle it.