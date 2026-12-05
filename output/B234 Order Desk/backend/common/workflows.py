"""The approved workflow transitions, exactly as the contract declares them."""

TRANSITIONS = {
        'order': {
            'ship': {
                'actor': 'manager',
                'irreversible': True,
                'principal': 'staff',
                'source': 'new',
                'target': 'shipped',
                'workflow_id': 'wf.ship',
            },
        },
    }

STATUS_FIELD = "status"
