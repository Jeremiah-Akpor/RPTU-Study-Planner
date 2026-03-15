
from ninja import Router
from .plan import router as plan_router
from .onboarding import router as onboarding_router

student_router = Router()
student_router.add_router("", plan_router, tags=["Student Plan"])
student_router.add_router("", onboarding_router, tags=["Student Onboarding"])


__all__ = ["student_router"]