from django import forms
from .models import Task
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import UploadedFile  # create a model to save files
from .models import Event
from .models import Alarm



class AlarmForm(forms.ModelForm):
    # Custom fields for the form (not part of the model)
    sound = forms.ChoiceField(
        choices=Alarm.SOUND_CHOICES,
        initial='default',
        widget=forms.RadioSelect(attrs={'class': 'd-none'})  # Hide the default radio buttons
    )
    
    recurrence_pattern = forms.ChoiceField(
        choices=Alarm.RECURRENCE_PATTERNS,
        initial='none',
        widget=forms.RadioSelect(attrs={'class': 'd-none'})  # Hide the default radio buttons
    )
    
    # Custom recurrence fields
    custom_interval = forms.IntegerField(
        min_value=1,
        required=False,
        initial=1
    )
    
    custom_period = forms.ChoiceField(
        choices=[('days', 'Days'), ('weeks', 'Weeks'), ('months', 'Months')],
        required=False,
        initial='days'
    )
    
    custom_days = forms.MultipleChoiceField(
        choices=Alarm.DAYS_OF_WEEK,
        required=False,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'd-none'})  # Hide the default checkboxes
    )
    
    class Meta:
        model = Alarm
        fields = ['title', 'alarm_time', 'description', 'is_active', 'alarm_type', 'task', 
                 'sound', 'recurrence_pattern']
        widgets = {
            'alarm_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'description': forms.Textarea(attrs={'rows': 3}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set the input format for datetime field
        self.fields['alarm_time'].input_formats = ['%Y-%m-%dT%H:%M']
        
        # If editing an existing alarm, set initial values for custom fields
        if self.instance and self.instance.pk:
            self.fields['sound'].initial = self.instance.sound
            self.fields['recurrence_pattern'].initial = self.instance.recurrence_pattern
            
            if self.instance.custom_recurrence:
                custom_data = self.instance.custom_recurrence
                self.fields['custom_interval'].initial = custom_data.get('interval', 1)
                self.fields['custom_period'].initial = custom_data.get('period', 'days')
                self.fields['custom_days'].initial = custom_data.get('days', [])
    
    def save(self, commit=True):
        alarm = super().save(commit=False)
        
        # Handle custom recurrence data
        if self.cleaned_data['recurrence_pattern'] == 'custom':
            custom_data = {
                'interval': self.cleaned_data.get('custom_interval', 1),
                'period': self.cleaned_data.get('custom_period', 'days'),
                'days': self.cleaned_data.get('custom_days', [])
            }
            alarm.custom_recurrence = custom_data
        else:
            alarm.custom_recurrence = None
        
        if commit:
            alarm.save()
        
        return alarm
    
    def clean(self):
        cleaned_data = super().clean()
        recurrence_pattern = cleaned_data.get('recurrence_pattern')
        
        # Validate custom recurrence settings
        if recurrence_pattern == 'custom':
            interval = cleaned_data.get('custom_interval')
            period = cleaned_data.get('custom_period')
            days = cleaned_data.get('custom_days')
            
            if not interval or interval < 1:
                self.add_error('custom_interval', 'Interval must be at least 1')
            
            if not period:
                self.add_error('custom_period', 'Please select a period')
            
            # For weekly custom recurrence, at least one day should be selected
            if period == 'weeks' and (not days or len(days) == 0):
                self.add_error('custom_days', 'Please select at least one day for weekly recurrence')
        
        return cleaned_data
# ✅ Registration Form
class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add Bootstrap classes to form fields
        for field_name in self.fields:
            self.fields[field_name].widget.attrs.update({'class': 'form-control'})

class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['title', 'description', 'priority', 'due_date', 'alarm_time', 'attachment', 'voice_note']

    # Optional fields
    title = forms.CharField(required=True, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter task title'}))
    description = forms.CharField(required=False, widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Enter description (optional)'}))
    priority = forms.ChoiceField(choices=Task.PRIORITY_CHOICES, required=False, widget=forms.Select(attrs={'class': 'form-select'}))
    due_date = forms.DateTimeField(required=False, widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}))
    alarm_time = forms.DateTimeField(required=False, widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}))
    attachment = forms.FileField(required=False, widget=forms.ClearableFileInput(attrs={'class': 'form-control'}))
    voice_note = forms.FileField(required=False, widget=forms.ClearableFileInput(attrs={'class': 'form-control'}))

class FileUploadForm(forms.ModelForm):
    class Meta:
        model = UploadedFile
        fields = ['file']  # the field in the mode
        


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ['title', 'description', 'full_description', 'link', 'start_time', 'end_time', 'category', 'tags', 'is_featured']
        widgets = {
            'start_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'end_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')
        if start_time and end_time and start_time >= end_time:
            raise forms.ValidationError("End time must be after start time.")
        return cleaned_data