from django.shortcuts import render, redirect, get_object_or_404
from userapp.fraud import COLS, probabilities, reasons, level, LEVELS
from django.conf import settings
from django.templatetags.static import static
from pathlib import Path
from userapp.models import userModel 
from adminapp.models import Predict
from django.contrib import messages
import pandas as pd
import numpy
from pickle import load
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score,f1_score, recall_score, precision_score, auc, roc_auc_score, roc_curve

# Create your views here.

def user_login(request):
    if request.method=="POST":
        email = request.POST.get("email")
        password = request.POST.get("pwd")
       
        try:         
            user_data = userModel.objects.get(email=email, password=password)
            if user_data.user_status == "pending":
                messages.info(request,'Your account status is pending.')
                return redirect('user_login')
            
            elif user_data.user_status == "rejected":
                messages.info(request,'Your account has been rejected.')
                return redirect('user_login')

            elif user_data.user_status == "accepted":
                request.session["id"] = user_data.user_id
                messages.success(request, 'You have successfully logged in!')
                return redirect("user_dash")
        except:
            messages.warning(request,'You have entered incorrect details.')
            return redirect("user_login")
    return render(request, 'userapp/user-login.html')

def user_dash(request):
    return render(request, 'userapp/user-dash.html')

def user_profile(request):
    s_id = request.session["id"]
    user = userModel.objects.get(user_id=s_id)
    if request.method == "POST":
        user.name = request.POST.get("name", user.name)
        user.email = request.POST.get("email", user.email)
        user.phone = request.POST.get("phone", user.phone)
        user.address = request.POST.get("address", user.address)
        image = request.FILES.get("img")
        if image:
            user.image = image
        user.save()
        messages.success(request, 'Successful edit!')

    profile_image_url = static('mainapp/images/profile-placeholder.svg')
    if user.image:
        image_name = user.image.name
        try:
            if user.image.storage.exists(image_name):
                profile_image_url = user.image.url
            elif image_name.startswith('media/'):
                # Older records stored "media/user/..." while files lived under MEDIA_ROOT/user/.
                legacy_name = image_name[len('media/'):]
                legacy_file = Path(settings.MEDIA_ROOT) / legacy_name
                if legacy_file.is_file():
                    profile_image_url = f"{settings.MEDIA_URL.rstrip('/')}/{legacy_name}"
        except (OSError, ValueError):
            pass

    context = {"user": user, "profile_image_url": profile_image_url}
    return render(request, 'userapp/user-profile.html', context)

def user_predict(request):
    if 'id' not in request.session:
        return redirect('user_login')
    if request.method == "POST":
        try:
            t = {c: request.POST[c] for c in COLS}
            prob = float(probabilities(pd.DataFrame([t]))[0])
        except (KeyError, ValueError):
            messages.warning(request, 'Enter a valid number in every field.')
            return redirect('user_predict')
        row = Predict.objects.create(user_id=request.session['id'], probability=prob,
                                     result=LEVELS[level(prob)][0], **t)
        return redirect('user_result', row.predict_id)
    return render(request, 'userapp/user-predict.html')


def user_result(request, id):
    pred = get_object_or_404(Predict, predict_id=id, user_id=request.session.get('id', 0))
    return render(request, 'userapp/user-result.html', {'p': pred, 'reasons': reasons(vars(pred)),
        'level': level(pred.probability), 'title': LEVELS[level(pred.probability)][0], 'advice': LEVELS[level(pred.probability)][1]})
