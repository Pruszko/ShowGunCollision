import logging

import BigWorld
from AvatarInputHandler.DynamicCameras.SniperCamera import SniperCamera
from vehicle_appearance.common_tank_appearance import CommonTankAppearance, PartProperties
from vehicle_systems.CompoundAppearance import CompoundAppearance
from vehicle_systems.components.highlighter import Highlighter, EdgeHighlightComponentArgs
from vehicle_systems.tankStructure import TankPartIndexes


logger = logging.getLogger(__name__)


def overrideIn(cls, condition=lambda: True):

    def _overrideMethod(func):
        if not condition():
            return func

        funcName = func.__name__

        if funcName.startswith("__"):
            funcName = "_" + cls.__name__ + funcName

        old = getattr(cls, funcName)

        def wrapper(*args, **kwargs):
            return func(old, *args, **kwargs)

        setattr(cls, funcName, wrapper)
        return wrapper
    return _overrideMethod


@overrideIn(SniperCamera)
def __showVehicle(func, self, show):
    func(self, show)

    player = BigWorld.player()
    vehicle = player.getVehicleAttached()
    if vehicle is None or not vehicle.isStarted:
        return

    # vehicle.show(show) also changes skipEdgeDrawerPass flag,
    # which controls, if edge drawer should be rendered,
    # when tank model collides with other tanks
    #
    # this basically works for entire tank, but since only gun
    # happens to consistently trigger its appearance, we do not care for entire tank edge drawer
    #
    # this once existed as a bug somewhere around WoT 1.29.0.0,
    # so now we basically deliberately reproduce that bug again
    # lmao
    appearance = vehicle.appearance  # type: CompoundAppearance
    appearance.compoundModel.skipEdgeDrawerPass = False


@overrideIn(CommonTankAppearance)
def construct(func, self, isPlayer, resourceRefs):
    compoundModel = resourceRefs[self.typeDescriptor.name]
    if not compoundModel.isValid():
        func(self, isPlayer, resourceRefs)
        return

    # some tanks have "edgeByVisualModel" property to False, resulting in absent edge drawer in sniper mode
    # we want it enabled, because without this, playing some tanks wouldn't display self gun collision
    #
    # by this, we forcefully ignore this setting from tank's XML and enable it
    #
    # we do it just before method execution, because this method is THICC as heck,
    # and I'm not sure if by calling it too late would mess up something
    if not self.typeDescriptor.gun.edgeByVisualModel:
        compoundModel.setPartProperties(TankPartIndexes.GUN, PartProperties.HIGHLIGHTABLE | PartProperties.HIGHLIGHTBYVISUAL)

    func(self, isPlayer, resourceRefs)


@overrideIn(Highlighter)
def __updateHighlightComponent(func, self, vehicle, status, args):
    # I want to always display self tank contours
    # and in arcade view, they are always visible
    # but in sniper view they are visible only if you are mouse hovering over ally/enemy tank
    #
    # it took me 2 days to find, where the heck this behavior is exactly defined,
    # and it is VERY hidden by those completely unnamed parameters
    # passed while creating EdgeHighlightComponent on gameObject in this method
    #
    # EDIT: EdgeHighlightComponentArgs is now present and it helps *a little*
    # so (very roughly, maybe slightly invalid):
    # - [0] -> int colorIndex; seems to be
    #          0 -> self,
    #          1 -> enemy,
    #          2 -> ally
    # - [1] -> int drawMode; seems to be
    #          0 -> always highlight
    #          1 -> only parts inside or behind frontal parts are highlighted
    #          2 -> this for some reason only highlights tank tracks (???)
    #          3 -> this looks like bugged 0 edgeMode
    # - [2] -> bool filled;
    #          when this is true, then contour will fully fill affected tank model;
    #              seems to fill with color of hovered tank ally/enemy
    #          when this is false, only contour will be rendered of affected tank model
    # - [3] -> bool who the heck knows what, it's named `isPlayer`;
    #          when this is True, self tank contours and displayed only on other tank hover,
    #          but when this is False, self tank contours are always displayed
    #
    # I've tried to mess up with it a little and I honestly don't know how it works
    # but forcing that [3] parameter to be always False for our tank makes self tank contours always visible
    # and I want that
    if self._Highlighter__isPlayersVehicle:
        argsList = list(args)
        argsList[3] = False
        args = EdgeHighlightComponentArgs(*argsList)

    func(self, vehicle, status, args)
