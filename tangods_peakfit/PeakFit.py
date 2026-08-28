#!/usr/bin/python3 -u
from tango import AttrWriteType, DevState, DeviceProxy, EventType
from tango.server import Device, attribute, command, device_property
from time import sleep

import numpy as np
import lmfit

class PeakFit(Device):

    data_source_device = device_property(dtype="str", default_value="domain/family/member")
    y_data_attribute_name = device_property(dtype="str", default_value="y_data")
    x_data_attribute_name = device_property(dtype="str", default_value="x_data")

    y_data = attribute(
        dtype=(float,),
        access=AttrWriteType.READ,
        max_dim_x=5000,
        label="y data",
        doc="input y data"
    )

    x_data = attribute(
        dtype=(float,),
        access=AttrWriteType.READ,
        max_dim_x=5000,
        label="x data",
        doc="input x data"
    )

    y_fit = attribute(
        dtype=(float,),
        access=AttrWriteType.READ,
        max_dim_x=5000,
        label="y fit",
        doc="fitted y data"
    )

    y_factor = attribute(
        dtype="DevDouble",
        access=AttrWriteType.READ_WRITE,
        label="y factor",
        memorized=True,
        hw_memorized=True,
        doc="Scaling factor applied to y data"
    )

    x_factor = attribute(
        dtype="DevDouble",
        access=AttrWriteType.READ_WRITE,
        label="x factor",
        memorized=True,
        hw_memorized=True,
        doc="Scaling factor applied to x data"
    )

    fit_model = attribute(
        dtype="DevEnum",
        enum_labels=["Gaussian", "Lorentzian", "Voigt", "SkewedGaussian", "SkewedVoigt"],
        access=AttrWriteType.READ_WRITE,
        label="Fit model",
        memorized=True,
        hw_memorized=True,
        doc="Model used to fit the peak in y data"
    )

    Amplitude = attribute(
        dtype="DevDouble",
        access=AttrWriteType.READ,
        label="Amplitude",
        doc="Amplitude of the fitted peak"
    )
    
    FWHM = attribute(
        dtype="DevDouble",
        access=AttrWriteType.READ,
        label="FWHM",
        doc="FWHM of the fitted peak"
    )

    FWHM_deconv = attribute(
        dtype="DevDouble",
        access=AttrWriteType.READ,
        label="FWHM deconv",
        doc="Deconvoluted FWHM of a single pulse"
    )

    Center = attribute(
        dtype="DevDouble",
        access=AttrWriteType.READ,
        label="Center",
        doc="Center of the fitted peak"
    )

    def init_device(self):
        Device.init_device(self)
        self.set_state(DevState.INIT)

        try:
            self._data_source_device = DeviceProxy(self.data_source_device)
            self._data_source_device.subscribe_event(
                self.y_data_attribute_name,
                EventType.DATA_READY_EVENT,
                self.fit_data
            )

            self.set_change_event("y_data", True, False)
            self.set_change_event("x_data", True, False)
            self.set_change_event("y_fit", True, False)
            self.set_change_event("Amplitude", True, False)
            self.set_change_event("FWHM", True, False)
            self.set_change_event("FWHM_deconv", True, False)
            self.set_change_event("Center", True, False)

            #self.set_archive_event("FWHM_deconv", True, False)

            self._y_factor = 1
            self._x_factor = 1
            self._fit_model = 0
            self._amplitude = 0
            self._sigma = 0
            self._fwhm = 0
            self._fwhm_deconv = 0
            self._center = 0
            self._model_fwhm = 1

            self._fit_count = 0

            self.set_state(DevState.ON)
        except:
            self.error_stream("Cannot connect to data source!")
            self.set_state(DevState.OFF)

    def delete_device(self):
        pass

    def read_y_data(self):
        return self._y_data
    
    def read_x_data(self):
        return self._x_data
    
    def read_y_fit(self):
        return self._y_fit
    
    def read_y_factor(self):
        return self._y_factor
    
    def write_y_factor(self, value):
        self._y_factor = value
    
    def read_x_factor(self):
        return self._x_factor
    
    def write_x_factor(self, value):
        self._x_factor = value
    
    def read_fit_model(self):
        return self._fit_model
    
    def write_fit_model(self, value):
        self._fit_model = value
        
        if value == 0:
            self._model_fwhm = 2.3548
            self._model_deconv = 1.414
        if value == 1:
            self._model_fwhm = 2
            self._model_deconv = 2
        if value == 2:
            self._model_fwhm = 3.6013
            self._model_deconv = 1.7
        if value == 3:
            self._model_fwhm = 2.3548
            self._model_deconv = 1.414
        if value == 4:
            self._model_fwhm = 3.6013
            self._model_deconv = 1.7
        
    def read_Amplitude(self):
        return self._amplitude
    
    def read_FWHM(self):
        return self._fwhm
    
    def read_FWHM_deconv(self):
        return self._fwhm_deconv
    
    def read_Center(self):
        return self._center
    
    def fit_data(self,evt):
        self._y_data = self._y_factor*self._data_source_device.read_attribute(self.y_data_attribute_name).value
        self._x_data = self._x_factor*self._data_source_device.read_attribute(self.x_data_attribute_name).value

        if np.mean(self._y_data) < 0.5:
            self._y_fit = None
            self._amplitude = None
            self._sigma = None
            self._fwhm = None
            self._fwhm_deconv = None
            self._center = None
            return 0

        mod = lmfit.models.ConstantModel()
        pars = lmfit.Parameters()

        if self._fit_model==0:
            mod += lmfit.models.GaussianModel()
        if self._fit_model==1:
            mod += lmfit.models.LorentzianModel()
        if self._fit_model==2:
            mod += lmfit.models.VoigtModel()
        if self._fit_model==3:
            mod += lmfit.models.SkewedGaussianModel()
            pars.add('gamma', value=1, vary=True)
        if self._fit_model==4:
            mod += lmfit.models.SkewedVoigtModel()
            pars.add('skew', value=0, vary=True)

        pars.add('c', value=self._y_data[0], vary=True)
        pars.add('amplitude', value=np.amax(self._y_data)-self._y_data[0], vary=True)
        pars.add('sigma', value=self._x_data[-1]/4, vary=True)
        pars.add('center', value=self._x_data[-1]/2, vary=True)

        result = mod.fit(self._y_data, pars, x=self._x_data, nan_policy='propagate')
        self._y_fit = result.best_fit

        self._background = result.best_values['c']
        #self._amplitude = result.best_values['amplitude']
        self._sigma = result.best_values['sigma']
        self._center = result.best_values['center']

        self._amplitude = np.amax(self._y_fit) - self._background

        #self._fwhm = self._sigma * self._model_fwhm
        y_peak = self._y_fit-self._background
        y_peak_fwhm = np.where(y_peak>=0.5*np.amax(y_peak))[0]
        self._fwhm = self._x_data[y_peak_fwhm[-1]] - self._x_data[y_peak_fwhm[0]]

        self._fwhm_deconv = self._fwhm / self._model_deconv

        #self._fit_count += 1

        self.push_change_event("y_data", self._y_data)
        self.push_change_event("x_data", self._x_data)
        self.push_change_event("y_fit", self._y_fit)
        self.push_change_event("Amplitude", self._amplitude)
        self.push_change_event("FWHM", self._fwhm)
        self.push_change_event("FWHM_deconv", self._fwhm_deconv)
        self.push_change_event("Center", self._center)

        #self.push_archive_event("FWHM_deconv", self._fwhm_deconv)

# start the server
if __name__ == "__main__":
    PeakFit.run_server()
