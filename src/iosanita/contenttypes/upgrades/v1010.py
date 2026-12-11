# -*- coding: utf-8 -*-
from . import logger
from plone import api
from plone.namedfile.file import NamedBlobImage

DEFAULT_PROFILE = "profile-iosanita.contenttypes:default"
PORTAL_TYPES = ["Event", "News Item", "Link", "File"]


def migrate_preview_image(obj):
    """"""
    rel = getattr(obj, "preview_image_link", None)
    if not rel:
        return False

    url = obj.absolute_url()

    if getattr(obj, "preview_image", None):
        logger.info("[SKIP] %s already preview_image", url)
    else:
        target = None
        if not rel.isBroken():
            target = rel.to_object
        image_field = getattr(target, "image", None) if target else None

        if not image_field:
            logger.warning("[BROKEN] %s: relation issue for", url)
        else:
            obj.preview_image = NamedBlobImage(
                data=image_field.data,
                filename=image_field.filename,
                contentType=image_field.contentType,
            )
            logger.info("[OK] %s <- %s", url, target.absolute_url())

    api.relation.delete(source=obj, relationship="preview_image_link")
    if "preview_image_link" in obj.__dict__:
        del obj.preview_image_link
        obj._p_changed = True

    obj.reindexObject()
    return True


def upgrade(context):
    logger.info(
        "Running upgrade (Python): volto.preview_image_link => volto.preview_image"
    )

    brains = api.content.find(portal_type=PORTAL_TYPES, unrestricted=True)
    tot = len(brains)
    for i, brain in enumerate(brains, start=1):
        obj = brain._unrestrictedGetObject()
        migrate_preview_image(obj)
        if i % 200 == 0:
            logger.info("Progress: %s/%s", i, tot)

    portal_types = api.portal.get_tool(name="portal_types")
    for ptype in PORTAL_TYPES:
        fti = portal_types[ptype]
        behaviors = [
            "volto.preview_image" if b == "volto.preview_image_link" else b
            for b in fti.behaviors
        ]
        fti.behaviors = tuple(dict.fromkeys(behaviors))

    context.runImportStepFromProfile(
        DEFAULT_PROFILE, "typeinfo", run_dependencies=False
    )
