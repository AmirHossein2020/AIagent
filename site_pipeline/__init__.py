"""Phase B2.2: the URL-driven reconstruction pipeline, static route only.

    from site_pipeline import ReconstructionConfig, reconstruct_website

    result = reconstruct_website(request, config=ReconstructionConfig(Path("f23_audit/x")))
    print(result.status, result.code, result.exit_code)

``reconstruct_website`` returns a :class:`site_pipeline.result.ReconstructionResult`
and never raises for a user or environment problem. There is no full-stack route
in this phase: :func:`site_pipeline.gate.authorize` refuses it by name.
"""

from site_pipeline.config import ReconstructionConfig
from site_pipeline.pipeline import reconstruct_website
from site_pipeline.result import ReconstructionResult

__all__ = ["ReconstructionConfig", "ReconstructionResult", "reconstruct_website"]
