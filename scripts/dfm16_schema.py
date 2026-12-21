"""Validate declared dialects; normalize legacy bounds in undeclared schemas."""
import copy
import jsonschema


def checked_schema(schema):
    schema = copy.deepcopy(schema)
    def repair(node):
        if not isinstance(node, dict):
            return
        for exclusive, bound in (('exclusiveMinimum', 'minimum'), ('exclusiveMaximum', 'maximum')):
            if isinstance(node.get(exclusive), bool):
                enabled = node.pop(exclusive)
                if enabled:
                    if bound not in node:
                        raise ValueError('Legacy exclusive bound without '+bound)
                    node[exclusive] = node.pop(bound)
        properties = node.get('properties', {})
        for name, child in properties.items():
            if isinstance(child, dict) and isinstance(child.get('required'), bool):
                if child.pop('required'):
                    if not isinstance(node.setdefault('required', []), list):
                        raise ValueError('Invalid parent required list')
                    if name not in node['required']:
                        node['required'].append(name)
        # Visit schema-valued keywords, never literal examples, const, or defaults.
        for key in ('properties', 'patternProperties', '$defs', 'definitions', 'dependentSchemas'):
            value = node.get(key)
            if isinstance(value, dict):
                for child in value.values():
                    repair(child)
        for key in ('items', 'additionalProperties', 'contains', 'propertyNames', 'not', 'if', 'then', 'else',
                    'unevaluatedProperties', 'unevaluatedItems'):
            repair(node.get(key))
        for key in ('allOf', 'anyOf', 'oneOf', 'prefixItems'):
            for child in node.get(key, []):
                repair(child)
    if isinstance(schema, dict) and '$schema' not in schema:
        repair(schema)
        schema['$schema'] = 'https://json-schema.org/draft/2020-12/schema'
    validator = jsonschema.validators.validator_for(schema)
    validator.check_schema(schema)
    return schema


_MAPS = ('properties', 'patternProperties', '$defs', 'definitions', 'dependentSchemas', 'propertiesDefinition')
_SINGLE = ('items', 'additionalItems', 'additionalProperties', 'contains', 'propertyNames', 'not', 'if', 'then', 'else', 'unevaluatedProperties', 'unevaluatedItems', 'contentSchema')
_LISTS = ('allOf', 'anyOf', 'oneOf', 'prefixItems')


def schema_nodes(schema):
    """Traverse schema positions, never instance-valued const/default/examples."""
    if not isinstance(schema, dict):
        return
    yield schema
    for key in _MAPS:
        value = schema.get(key)
        if isinstance(value, dict):
            for child in value.values():
                yield from schema_nodes(child)
    for key in _SINGLE:
        value = schema.get(key)
        if isinstance(value, list):
            for child in value:
                yield from schema_nodes(child)
        else:
            yield from schema_nodes(value)
    for key in _LISTS:
        for child in schema.get(key, []):
            yield from schema_nodes(child)
    components = schema.get('components', {})
    if isinstance(components, dict) and isinstance(components.get('schemas'), dict):
        for child in components['schemas'].values():
            yield from schema_nodes(child)
    dependencies = schema.get('dependencies', {})
    if isinstance(dependencies, dict):
        for child in dependencies.values():
            if isinstance(child, dict):
                yield from schema_nodes(child)


def preflight_schema(schema):
    """Repair a documented definition alias; resolve every local reference offline.

    External or independently scoped references stay held rather than being fetched
    during validation. Literal instance data is not interpreted as a schema.
    """
    from urllib.parse import unquote
    schema = copy.deepcopy(schema)
    for node in list(schema_nodes(schema)):
        if 'propertiesDefinition' in node:
            alias = node['propertiesDefinition']
            if not isinstance(alias, dict) or any(not isinstance(x, (dict, bool)) for x in alias.values()):
                raise ValueError('Invalid propertiesDefinition schema map')
            existing = node.get('definitions', {})
            if not isinstance(existing, dict) or any(k in existing and existing[k] != value for k, value in alias.items()):
                raise ValueError('Conflicting definitions and propertiesDefinition')
            node['definitions'] = {**existing, **copy.deepcopy(alias)}
            del node['propertiesDefinition']
    schema = checked_schema(schema)
    nodes = list(schema_nodes(schema))
    validator = jsonschema.validators.validator_for(schema)
    for node in nodes:
        components = node.get('components', {})
        if isinstance(components, dict) and isinstance(components.get('schemas'), dict):
            for child in components['schemas'].values():
                validator.check_schema(child)
    anchors = {}
    for node in nodes:
        for keyword in ('$anchor', '$dynamicAnchor'):
            if keyword in node:
                name = node[keyword]
                if name in anchors and anchors[name] is not node:
                    raise ValueError('Ambiguous schema anchor: '+name)
                anchors[name] = node
    references = [(node, key, node[key]) for node in nodes for key in ('$ref', '$dynamicRef', '$recursiveRef') if key in node]
    if references and any(node is not schema and ('$id' in node or 'id' in node) for node in nodes):
        raise ValueError('Nested reference resource scope requires separate review')
    known_nodes = {id(node) for node in nodes}
    edges = {}
    for node, key, ref in references:
        if key != '$ref':
            raise ValueError('Dynamic/recursive reference requires separate review')
        if not isinstance(ref, str) or not ref.startswith('#'):
            raise ValueError('External reference requires separate review: '+str(ref))
        fragment = unquote(ref[1:])
        target = schema
        if fragment.startswith('/'):
            for raw in fragment[1:].split('/'):
                token = raw.replace('~1', '/').replace('~0', '~')
                try:
                    target = target[int(token)] if isinstance(target, list) else target[token]
                except (KeyError, IndexError, TypeError, ValueError):
                    # A missing legacy/modern definition namespace can be repaired
                    # only when the exact same pointer suffix exists in the other.
                    alternate = None
                    for before, after in (('/definitions/', '/$defs/'), ('/$defs/', '/definitions/')):
                        if fragment.startswith(before):
                            alternate = after + fragment[len(before):]
                    parts = fragment[1:].split('/')
                    if len(parts) >= 2 and parts[1].replace('~1', '/').replace('~0', '~') in schema.get(parts[0], {}):
                        raise ValueError('Unresolved schema reference inside existing definition: '+ref) from None
                    if alternate is None:
                        raise ValueError('Unresolved schema reference: '+ref) from None
                    target = schema
                    try:
                        for part in alternate[1:].split('/'):
                            part = part.replace('~1', '/').replace('~0', '~')
                            target = target[int(part)] if isinstance(target, list) else target[part]
                    except (KeyError, IndexError, TypeError, ValueError):
                        raise ValueError('Unresolved schema reference: '+ref) from None
                    node[key] = '#' + alternate
                    break
        elif fragment:
            if fragment not in anchors:
                raise ValueError('Unresolved schema anchor: '+ref)
            target = anchors[fragment]
        if not isinstance(target, (dict, bool)):
            raise ValueError('Reference target is not a schema: '+ref)
        if isinstance(target, dict):
            if id(target) not in known_nodes:
                raise ValueError('Reference outside supported schema positions: '+ref)
            edges[id(node)] = id(target)
    for start in edges:
        visited = set()
        while start in edges:
            if start in visited:
                raise ValueError('Non-progressing schema reference cycle')
            visited.add(start)
            start = edges[start]
    return schema


def corrected_schema_messages(messages, previous, corrected):
    """Keep the source document intact and explicitly supersede repaired schema text."""
    if previous == corrected:
        return copy.deepcopy(messages)
    import json
    note = ('Use this corrected JSON schema as authoritative, replacing any earlier schema in the request. '
            'Keep the supplied document unchanged. Return only the JSON value.\n' + json.dumps(corrected, ensure_ascii=False))
    messages = copy.deepcopy(messages)
    if messages and messages[0]['role'] == 'system':
        messages[0]['content'] += '\n\n' + note
    else:
        messages.insert(0, dict(role='system', content=note))
    return messages
