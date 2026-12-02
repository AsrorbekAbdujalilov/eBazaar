from django.contrib import admin

from .models import Preset, PresetItem

admin.site.register(Preset)
admin.site.register(PresetItem)
