"""Expose the actual identifier contract to future model requests.

The v1 pilot's second request was rejected because both proposed identifiers
exceeded a validator limit absent from the tool schema and prompt. This module
does not rewrite that response or change the frozen v1 experiment. A new study
must explicitly bind this schema and charge any new model request.
"""
import copy

from repro.monitor_learning.proposal import TOOL as V1_TOOL,SYSTEM as V1_SYSTEM,validate_population

TOOL=copy.deepcopy(V1_TOOL)
TOOL['function']['parameters']['properties']['pairs']['items']['properties']['id']={
    'type':'string','minLength':1,'maxLength':40,'pattern':'^[a-z][a-z0-9_]{0,39}$',
    'description':'Unique short identifier: 1–40 lowercase letters, digits or underscores, starting with a letter.'}
SYSTEM=V1_SYSTEM+'\nEach candidate id must have 1–40 characters, start with a lowercase letter, and contain only lowercase letters, digits or underscores. Use short names.\n'
