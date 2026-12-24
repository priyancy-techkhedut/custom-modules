import re

from odoo import api, fields, models


class HalVehicleType(models.Model):
    """Vehicle type (listing filter), e.g. "Pop-up Roof"."""
    _name = 'hal.vehicle.type'
    _description = 'Vehicle Type'
    _order = 'sequence, name'

    name = fields.Char(string='Name', required=True, translate=True)
    sequence = fields.Integer(string='Sequence', default=10)
    active = fields.Boolean(string='Active', default=True)


class HalVehicleSeat(models.Model):
    """Seating capacity (listing filter), e.g. "7 Seater"."""
    _name = 'hal.vehicle.seats'
    _description = 'Vehicle Seating Capacity'
    _order = 'sequence, name'

    name = fields.Char(string='Name', required=True, translate=True)
    sequence = fields.Integer(string='Sequence', default=10)
    active = fields.Boolean(string='Active', default=True)


class HalVehicleChassis(models.Model):
    """Base chassis a conversion is available on (listing filter)."""
    _name = 'hal.vehicle.chassis'
    _description = 'Vehicle Chassis'
    _order = 'sequence, name'

    name = fields.Char(string='Name', required=True, translate=True)
    # D4: make / model of the vehicle pages for Google (structured data)
    make = fields.Char(string='Make', help='The vehicle make, e.g. Toyota: the brand of the vehicles built on this '
                                           'chassis for Google; the rest of the name is the model.')
    sequence = fields.Integer(string='Sequence', default=10)
    active = fields.Boolean(string='Active', default=True)

    @api.model
    def _hal_fill_default_make(self):
        """D4, on every install / update: the Land Cruiser chassis without a make get "Toyota" (Google's vehicle
        make); a make entered in the backend is never changed."""
        for chassis in self.with_context(active_test=False).search([('make', '=', False)]):
            if re.match(r'(toyota|land\s*cruiser|lc\s*\d+)\b', (chassis.with_context(lang='en_US').name or '').strip(),
                        re.IGNORECASE):
                chassis.make = 'Toyota'

    def hal_model_name(self):
        """The model of the chassis: its name without the make ("Toyota Land Cruiser 79" -> "Land Cruiser 79")."""
        self.ensure_one()
        name, make = (self.name or '').strip(), (self.make or '').strip()
        if make and name.lower().startswith(make.lower() + ' '):
            return name[len(make):].strip()
        return name
