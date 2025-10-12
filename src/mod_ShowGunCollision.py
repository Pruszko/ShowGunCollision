import BigWorld
from AvatarInputHandler.DynamicCameras.SniperCamera import SniperCamera
from vehicle_systems.CompoundAppearance import CompoundAppearance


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

