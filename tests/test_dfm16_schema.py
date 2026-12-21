import jsonschema
import pytest
from scripts.dfm16_schema import checked_schema


def test_legacy_bounds_preserve_semantics():
    s = checked_schema({'type': 'number', 'minimum': 0, 'exclusiveMinimum': True})
    jsonschema.validate(1, s)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(0, s)


def test_required_const_and_data_untouched():
    s = checked_schema({'type': 'object', 'properties': {'x': {'const': 2, 'required': True}},
                        'examples': [{'required': True, 'exclusiveMinimum': True}]})
    assert s['examples'][0]['exclusiveMinimum'] is True
    for value in ({}, {'x': 3}):
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(value, s)
    jsonschema.validate({'x': 2}, s)


def test_declared_draft_four():
    s = checked_schema({'$schema': 'http://json-schema.org/draft-04/schema#',
                        'minimum': 0, 'exclusiveMinimum': True})
    assert s['exclusiveMinimum'] is True


def test_malformed_bound_held():
    with pytest.raises(ValueError):
        checked_schema({'exclusiveMinimum': True})

from scripts.dfm16_schema import preflight_schema

def test_definition_alias_repairs_actual_reference_and_preserves_constraints():
 original={'type':'object','properties':{'location':{'$ref':'#/definitions/Location'}},'required':['location'],'propertiesDefinition':{'Location':{'type':'integer','minimum':1}},'examples':[{'propertiesDefinition':{'x':2}}]}
 fixed=preflight_schema(original)
 jsonschema.validate({'location':1},fixed)
 with pytest.raises(jsonschema.ValidationError):jsonschema.validate({'location':0},fixed)
 assert 'propertiesDefinition' in original and fixed['examples']==original['examples']
 assert preflight_schema(fixed)==fixed

@pytest.mark.parametrize('schema',[
 {'$ref':'#/definitions/missing'},
 {'$ref':'https://example.org/remote'},
 {'definitions':{'X':{'type':'string'}},'propertiesDefinition':{'X':{'type':'integer'}}},
 {'$ref':'#/description','description':'not a schema'},
 {'$ref':'#missing'},
])
def test_bad_references_fail_before_generation(schema):
 with pytest.raises(ValueError):preflight_schema(schema)

def test_escaped_pointer_and_local_recursive_object():
 s=preflight_schema({'type':'object','properties':{'next':{'$ref':'#'},'x':{'$ref':'#/$defs/a~1b'}},'$defs':{'a/b':{'type':'integer'}}})
 jsonschema.validate({'next':{'x':2}},s)
 with pytest.raises(jsonschema.ValidationError):jsonschema.validate({'x':'bad'},s)

def test_reference_text_inside_literal_data_not_resolved():
 s=preflight_schema({'const':{'$ref':'https://not-a-schema','propertiesDefinition':'literal'}})
 jsonschema.validate({'$ref':'https://not-a-schema','propertiesDefinition':'literal'},s)

def test_answer_request_blocks_bad_or_unprepared_schema_before_http():
 from scripts.dfm16_answer_adapter import Answers
 adapter=Answers('/tmp/unused-input','/tmp/unused-output','http://unused')
 with pytest.raises(ValueError,match='Unresolved'):
  adapter.request({'messages':[],'schema':{'$ref':'#/definitions/Missing'}})
 with pytest.raises(ValueError,match='versioned preparation'):
  adapter.request({'messages':[],'schema':{'propertiesDefinition':{'X':{'type':'string'}},'$ref':'#/definitions/X'}})
 schema=preflight_schema({'type':'string'})
 assert adapter.request({'messages':[],'schema':schema})['messages']==[]

@pytest.mark.parametrize('actual,ref',[('$defs','#/definitions/X'),('definitions','#/$defs/X')])
def test_unambiguous_definition_namespace(actual,ref):
 s=preflight_schema({actual:{'X':{'type':'integer'}},'$ref':ref})
 jsonschema.validate(3,s)
 with pytest.raises(jsonschema.ValidationError):jsonschema.validate('bad',s)
 assert s['$ref']=='#/'+actual+'/X'

def test_existing_reference_not_retargeted_to_different_definition():
 s=preflight_schema({'definitions':{'X':{'type':'string'}},'$defs':{'X':{'type':'integer'}},'$ref':'#/definitions/X'})
 assert s['$ref']=='#/definitions/X'
 jsonschema.validate('yes',s)
 with pytest.raises(jsonschema.ValidationError):jsonschema.validate(1,s)

def test_schema_correction_preserves_document_and_existing_system():
 from scripts.dfm16_schema import corrected_schema_messages
 source=[{'role':'system','content':'Extract facts.'},{'role':'user','content':'Exact original document and old schema.'}]
 result=corrected_schema_messages(source,{'type':'string'},{'type':'integer'})
 assert len(result)==2 and result[1]==source[1]
 assert result[0]['content'].startswith('Extract facts.') and 'authoritative' in result[0]['content']
 assert source[0]['content']=='Extract facts.'

def test_bad_nested_pointer_does_not_switch_existing_definition():
 with pytest.raises(ValueError):
  preflight_schema({'definitions':{'X':{'type':'string'}},'$defs':{'X':{'properties':{'y':{'type':'number'}}}},'$ref':'#/definitions/X/properties/y'})

@pytest.mark.parametrize('schema',[{'$ref':'#'}, {'$ref':'#/const','const':{'$ref':'#/missing'}}])
def test_reference_cycles_and_uninspected_literal_targets_are_held(schema):
 with pytest.raises(ValueError):preflight_schema(schema)

def test_component_schema_references_are_fully_inspected():
 s=preflight_schema({'$ref':'#/components/schemas/X','components':{'schemas':{'X':{'type':'integer'}}}})
 jsonschema.validate(2,s)
 with pytest.raises(jsonschema.ValidationError):jsonschema.validate('bad',s)
 with pytest.raises(ValueError):preflight_schema({'$ref':'#/components/schemas/X','components':{'schemas':{'X':{'$ref':'#/missing'}}}})
