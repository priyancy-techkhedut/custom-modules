from odoo import fields, models, api


class HalVehicle(models.Model):
    _name = "hal.vehicle"
    _inherit = ["mail.thread"]
    _description = "Vehicle"
    _order = "sequence, name"

    name = fields.Char(string="Name", required=True, help="e.g. LC 7SX")
    sequence = fields.Integer(string="Sequence", default=10)
    active = fields.Boolean(string="Active", default=True)
    company_id = fields.Many2one('res.company', string='Company', required=True, index=True,
                                 default=lambda self: self.env.company)

    is_publish = fields.Boolean(string="Publish On Web ?")
    vehicle_type_id = fields.Many2one(
        "hal.vehicle.type", string="Type", help="e.g. Safari Vehicle Conversion"
    )

    # ---- media ----
    image_1920 = fields.Image(string="Main Image", max_width=1920, max_height=1920)
    gallery_image_ids = fields.One2many(
        "hal.vehicle.image", "vehicle_id", string="Gallery Images"
    )
    # ---- badge / review ----
    badge_text = fields.Char(string="Badge", help="e.g. Toyota Approved Conversion")
    rating = fields.Float(string="Rating", digits=(2, 1))
    review_count = fields.Integer(string="Review Count")
    built_to_order = fields.Boolean(string="Built to Order", default=True)

    # ---- description tab ----
    description = fields.Html(string="Description")
    home_description = fields.Text(string="Home Page Description", required=True)

    # ---- overview tab ----
    overview = fields.Html(string="Overview")

    # ---- spec grid ----
    seats = fields.Integer(string="Seats")
    seats_label = fields.Char(string="Seats Label", default="Safari layout")

    drive_type = fields.Char(string="Drive Type",)
    drive_type_label = fields.Char(string="Drive Type Label", default="Full-time drive")

    base_platform = fields.Char(string="Base Platform")
    base_platform_label = fields.Char(string="Base Platform Label", default="Base platform")
    warranty_years = fields.Integer(string="Warranty (Years)")
    warranty_km = fields.Integer(string="Warranty (KM)")

    # ---- pricing ----
    currency_id = fields.Many2one(
        "res.currency", string="Currency",
        default=lambda self: self.env.company.currency_id,
    )

    price = fields.Monetary(string="Starting Price", currency_field="currency_id")
    price_note = fields.Char(
        string="Price Note",
        default="Ex-works Arusha. Final price depends on base vehicle and selected options.",
    )

    # ---- contact box ----
    contact_phone = fields.Char(string="Contact Phone")
    contact_email = fields.Char(string="Contact Email")
    contact_note = fields.Text(string="Contact Note")

    # ---- brochure ----
    brochure = fields.Binary(string="Brochure")
    brochure_filename = fields.Char(string="Brochure Filename")

    # ---- similar vehicles ----
    similar_vehicle_ids = fields.Many2many(
        "hal.vehicle",
        "hal_vehicle_similar_rel",
        "vehicle_id",
        "similar_vehicle_id",
        string="Similar Vehicles",
    )

    # ---- highlights ----
    highlight_ids = fields.One2many(
        "hal.vehicle.highlight", "vehicle_id", string="Highlights")

    spec_template_id = fields.Many2one( "vehicle.specification.template",string="Template" )

    comfort_ids = fields.One2many(
        "hal.vehicle.comfort", "vehicle_id", string="Comfort Features"
    )
    equipment_ids = fields.One2many(
        "hal.vehicle.equipment", "vehicle_id", string="Safari Equipment"
    )
    durability_ids = fields.One2many(
        "hal.vehicle.durability", "vehicle_id", string="Durability Features"
    )

    # specification fields
    base_platform = fields.Char(string="Base Platform", help="e.g. Toyota Land Cruiser")
    drive_type = fields.Char(string="Drive", help="e.g. 4x4")
    transmission = fields.Char(string="Transmission", help="e.g. Manual / Automatic")
    fuel_type = fields.Char(string="Fuel Type", help="e.g. Diesel")
    fuel_capacity = fields.Char(string="Fuel Capacity", help="e.g. 0000 L")

    # seating = fields.Char(string="Seating", help="e.g. 7 forward-facing")
    seat_id = fields.Many2one('hal.vehicle.seats',string='Seats', ondelete='restrict')
    roof_type = fields.Char(string="Roof", help="e.g. Full-length pop-up")
    luggage = fields.Char(string="Luggage", help="e.g. Rear compartment + roof rack")
    ground_clearance = fields.Char(string="Ground Clearance", help="e.g. 0000 mm")
    kerb_weight = fields.Char(string="Kerb Weight", help="e.g. 0000 kg")

    conversion_type = fields.Char(string="Conversion", help="e.g. Toyota approved")
    built_at = fields.Char(string="Built At", help="e.g. Arusha, Tanzania")
    lead_time = fields.Char(string="Lead Time", help="e.g. On request")
    warranty = fields.Char(string="Warranty", help="e.g. 3 years / 100,000 km")
    export_availability = fields.Char(string="Export", help="e.g. Available worldwide")
    
    # vehicle accessories
    vehicle_accessories_ids = fields.Many2many(
        'product.template',
        'vehicle_accessory_products_rel',
        'vehicle_id',
        'product_id'
        'Accessories'
    )

    # @api.model
    # def default_get(self, fields_list):
    #     """A new vehicle belongs to the website of the selected company once there are regions (CR7).
    #     (Not a field default: that one would also run when the column is added on upgrade.)"""
    #     res = super().default_get(fields_list)
    #     if 'website_id' in fields_list and not res.get('website_id'):
    #         website = self._hal_default_website()
    #         if website:
    #             res['website_id'] = website.id
    #     return res

    @api.onchange("spec_template_id")
    def _onchange_spec_template_id(self):
        if not self.spec_template_id:
            return

        template = self.spec_template_id

        self.base_platform = template.base_platform
        self.drive_type = template.drive_type
        self.transmission = template.transmission
        self.fuel_type = template.fuel_type
        self.fuel_capacity = template.fuel_capacity

        self.seat_id = template.seat_id.id
        self.roof_type = template.roof_type
        self.luggage = template.luggage
        self.ground_clearance = template.ground_clearance
        self.kerb_weight = template.kerb_weight

        self.conversion_type = template.conversion_type
        self.built_at = template.built_at
        self.lead_time = template.lead_time
        self.warranty = template.warranty
        self.export_availability = template.export_availability