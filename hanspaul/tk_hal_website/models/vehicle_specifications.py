from odoo import fields, models



class HalVehicleSpecTemplate(models.Model):
    _name = "vehicle.specification.template"
    _description = "Vehicle Specification. Template"
    _order = "name"


    name = fields.Char(string="Title", required=True)
    active = fields.Boolean(string="Active", default=True)

    base_platform = fields.Char(string="Base Platform", help="e.g. Toyota Land Cruiser")
    drive_type = fields.Char(string="Drive", help="e.g. 4x4")
    transmission = fields.Char(string="Transmission", help="e.g. Manual / Automatic")
    fuel_type = fields.Char(string="Fuel Type", help="e.g. Diesel")
    fuel_capacity = fields.Char(string="Fuel Capacity", help="e.g. 0000 L")

    seating = fields.Char(string="Seating", help="e.g. 7 forward-facing")
    roof_type = fields.Char(string="Roof", help="e.g. Full-length pop-up")
    luggage = fields.Char(string="Luggage", help="e.g. Rear compartment + roof rack")
    ground_clearance = fields.Char(string="Ground Clearance", help="e.g. 0000 mm")
    kerb_weight = fields.Char(string="Kerb Weight", help="e.g. 0000 kg")

    conversion_type = fields.Char(string="Conversion", help="e.g. Toyota approved")
    built_at = fields.Char(string="Built At", help="e.g. Arusha, Tanzania")
    lead_time = fields.Char(string="Lead Time", help="e.g. On request")
    warranty = fields.Char(string="Warranty", help="e.g. 3 years / 100,000 km")
    export_availability = fields.Char(string="Export", help="e.g. Available worldwide")

class HalAccessorySpecificationTemplate(models.Model):
    _name = "hal.accessory.specification.template"
    _description = "Accessory Specification Template"
    _order = "name"

    name = fields.Char(string="Title", required=True)

    # Construction
    material = fields.Char(string="Material", help="e.g. Steel tube & plate")
    finish = fields.Char(string="Finish", help="e.g. Powder coated black")
    welding = fields.Char(string="Welding", help="e.g. Jig-welded")
    weight = fields.Char(string="Weight", help="e.g. 000 kg")
    built_at = fields.Char(string="Built At", help="e.g. Arusha, Tanzania")

    # Features
    winch_mount = fields.Char(string="Winch Mount", help="e.g. Integrated")
    recovery_points = fields.Char(string="Recovery Points", help="e.g. 2, rated")
    light_mounts = fields.Char(string="Light Mounts", help="e.g. Driving & spot")
    headlight_guards = fields.Char(string="Headlight Guards", help="e.g. Included")
    aerial_mounts = fields.Char(string="Aerial Mounts", help="e.g. 2")

    # Supply
    fitment = fields.Char(string="Fitment", help="e.g. Land Cruiser 79 & 76")
    lead_time = fields.Char(string="Lead Time", help="e.g. On request")
    warranty = fields.Char(string="Warranty", help="e.g. 12 months")
    delivery = fields.Char(string="Delivery", help="e.g. East Africa")
    export = fields.Char(string="Export", help="e.g. On request")
