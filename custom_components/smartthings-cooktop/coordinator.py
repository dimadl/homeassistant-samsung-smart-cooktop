from datetime import time, timedelta
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util
from .smart_things_api import CooktopAPI
import logging

_LOGGER = logging.getLogger(__name__)

DEFAULT_UPDATE_INTERVAL = timedelta(seconds=7)
# Used at night (Home Assistant local time) while the cooktop is off
NIGHT_UPDATE_INTERVAL = timedelta(seconds=60)
NIGHT_START = time(23, 0)
NIGHT_END = time(7, 0)

class CooktopDataUpdateCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, cooktop_api: CooktopAPI, device_id, burner_ids):
        super().__init__(
            hass,
            _LOGGER,
            name="Cooktop Coordinator",
            update_interval=DEFAULT_UPDATE_INTERVAL,
        )
        self._cooktop_api = cooktop_api
        self._device_id = device_id
        self._burner_ids = burner_ids

    @property
    def burner_ids(self):
        return self._burner_ids

    async def _async_update_data(self):
        _LOGGER.info("Running the job to retrieve the cooktop details")
        data = self.data
        try:
            data = await self._cooktop_api.async_get_cooktop_burners_status(self._device_id, self._burner_ids)
            return data
        finally:
            # A failed poll keeps following the last known cooktop state
            self.update_interval = self._get_update_interval(data)

    @staticmethod
    def _get_update_interval(data):
        now = dt_util.now().time()
        is_night = now >= NIGHT_START or now < NIGHT_END
        if is_night and data is not None and not _is_in_use(data):
            return NIGHT_UPDATE_INTERVAL
        return DEFAULT_UPDATE_INTERVAL

def _is_in_use(data):
    return data["power"] or any(burner["level"] for burner in data["burners"].values())
