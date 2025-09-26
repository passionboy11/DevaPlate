# plate/views.py
import os
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.core.files.storage import FileSystemStorage
from django.contrib import messages
from django.contrib.auth import login
from .forms import SignUpForm
from .models import PlatePrediction
from .services import run_pipeline  # swap with your real function

def signup(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("dashboard")
    else:
        form = SignUpForm()
    return render(request, "registration/signup.html", {"form": form})

@login_required
def dashboard(request):
    # Upload/select UI; actual detection happens when user clicks "Detect"
    return render(request, "plate/dashboard.html")

@login_required
def detect_plate(request):
    if request.method != "POST" or "image" not in request.FILES:
        messages.error(request, "Please choose an image.")
        return redirect("dashboard")

    image = request.FILES["image"]

    # Save to a per-user folder
    user_dir = os.path.join("media", "users", str(request.user.id))
    os.makedirs(user_dir, exist_ok=True)
    fs = FileSystemStorage(location=user_dir, base_url=f"/media/users/{request.user.id}/")
    filename = fs.save(image.name, image)
    saved_path = fs.path(filename)  # absolute local path
    file_url = fs.url(filename)

    # Run prediction
    predicted = run_pipeline(saved_path)

    # Save record in DB
    record = PlatePrediction.objects.create(
        user=request.user,
        image=os.path.join(f"users/{request.user.id}", filename),  # relative to MEDIA_ROOT
        predicted_text=predicted,
        file_path=saved_path,
    )

    return render(request, "plate/result.html", {
        "image_url": file_url,
        "predicted": predicted,
        "record": record,
    })

@login_required
def history(request):
    records = PlatePrediction.objects.filter(user=request.user).order_by("-created_at")
    return render(request, "plate/history.html", {"records": records})
