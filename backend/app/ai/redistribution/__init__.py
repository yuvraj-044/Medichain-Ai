"""
Redistribution AI Package

AI modules for smart resource redistribution:
- validator: Business rule validation for transfers
- matcher: Donor-recipient matching algorithms
- optimizer: Transfer allocation optimization (deterministic, OR-Tools replaceable)
"""

from app.ai.redistribution.validator import (
    RedistributionValidator,
    ValidationResult,
    ValidationError,
    TransferItemValidation,
)

from app.ai.redistribution.matcher import (
    RedistributionMatcher,
    DonorCandidate,
    RecipientNeed,
    TransferMatch,
    PriorityLevel,
)

from app.ai.redistribution.optimizer import (
    RedistributionOptimizer,
    OptimizationConfig,
    OptimizedTransferPlan,
    OptimizationObjective,
    optimize_transfer_allocation,
)

__all__ = [
    # Validator
    "RedistributionValidator",
    "ValidationResult",
    "ValidationError",
    "TransferItemValidation",
    # Matcher
    "RedistributionMatcher",
    "DonorCandidate",
    "RecipientNeed",
    "TransferMatch",
    "PriorityLevel",
    # Optimizer
    "RedistributionOptimizer",
    "OptimizationConfig",
    "OptimizedTransferPlan",
    "OptimizationObjective",
    "optimize_transfer_allocation",
]