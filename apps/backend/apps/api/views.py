from ninja import NinjaAPI
from apps.catalog.api import (
    program_router,
    po_version_router,
    bucket_router,
    specialization_router,
    module_router,
    denylist_router,
    supplementary_router,
)
from apps.rules.api import plan_router, ruleset_rules_router
from apps.student.api import student_router
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from ninja.security import django_auth

@login_required
def protected_docs(request):
    return redirect("/api/docs")


api = NinjaAPI(
    title="RPTU Study Planner API",
    version="1.0.0",
    description="API for managing academic programs, PO versions, buckets, specializations, modules, and denylist.",
    auth=django_auth,
)


# Include the catalog router
api.add_router("/catalog/programs/", program_router, tags=["Programs"])
api.add_router("/catalog/po_versions/", po_version_router, tags=["PO Versions"])
api.add_router("/catalog/buckets/", bucket_router, tags=["Buckets"])
api.add_router(
    "/catalog/specializations/", specialization_router, tags=["Specializations"]
)
api.add_router("/catalog/modules/", module_router, tags=["Modules"])
api.add_router("/catalog/denylist/", denylist_router, tags=["Denylist"])
api.add_router("/catalog/supplementary/", supplementary_router, tags=["Supplementary"])
api.add_router("/rules/plan", plan_router, tags=["Rules Plan Validation"])
api.add_router("/rules", ruleset_rules_router, tags=["Ruleset Rules"])
api.add_router("/student", student_router, tags=["Student Plan"])


@api.get("/health/", auth=None)
def health_check(request):
    """
    Perform a health check for the API.

    Args:
        request: The HTTP request object.

    Returns:
        dict: A dictionary containing the health status of the API.
    """
    return {"status": "ok"}
