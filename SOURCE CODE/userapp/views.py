from django.shortcuts import render, redirect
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
    if request.method=="POST":
        type = request.POST.get('type')
        amount  = request.POST.get('amount')
        amount = float(amount)
        oldbalanceOrg  = request.POST.get('oldbalanceOrg')
        newbalanceOrig  = request.POST.get('newbalanceOrig')
        oldbalanceDest  = request.POST.get('oldbalanceDest')
        newbalanceDest = request.POST.get('newbalanceDest')

        encoder=load(open(r'algorithms\encoder\encoder.pkl','rb'))
        type = encoder.transform([type])
        data = {
            'type': type,
            'amount': amount,
            'oldbalanceOrg': oldbalanceOrg,
            'newbalanceOrig': newbalanceOrig,
            'oldbalanceDest': oldbalanceDest,
            'newbalanceDest': newbalanceDest,
        }
        df = pd.DataFrame(data, index=[0])
        model = load(open(r'algorithms\algo\AdaBoostClassifier.pkl','rb'))
        prediction=model.predict(df)
        
        predictio = prediction[0]
        if predictio == 0:
            result = 'Genuine'
        elif predictio == 1:
            result = 'Fake'
        print(predictio,result,'result')
        predictid = Predict.objects.create(
            type=type,
            amount = amount,
            oldbalanceOrg=oldbalanceOrg,
            newbalanceOrig=newbalanceOrig,
            oldbalanceDest=oldbalanceDest,
            newbalanceDest=newbalanceDest,
            result = result
        )
        id =predictid.predict_id
        # data = Predict.objects.all().order_by('-predict_id').first()
        # type = data.type
        # oldbalanceOrg=  data.oldbalanceOrg,
        # newbalanceOrig= data.newbalanceOrig,
        # oldbalanceDest= data.oldbalanceDest,
        # newbalanceDest= data.newbalanceDest,
        # result = data.result
        # context = {
        #     'type':type,
        #     'obo':oldbalanceOrg,
        #     'nbo':newbalanceOrig,
        #     'obd':oldbalanceDest,
        #     'nbd':newbalanceDest,
        #     'res':result,
        # }
        return redirect('user_result', id)  
    return render(request,'userapp/user-predict.html')


def user_result(request, id):
    pred = Predict.objects.get(predict_id= id)
    return render(request, 'userapp/user-result.html', {'p':pred})
