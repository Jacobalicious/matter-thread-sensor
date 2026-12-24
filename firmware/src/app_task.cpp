/*
 * Copyright (c) 2025 Nordic Semiconductor ASA
 *
 * SPDX-License-Identifier: LicenseRef-Nordic-5-Clause
 */

#include "app_task.h"

#include "app/matter_init.h"
#include "app/task_executor.h"
#include "board/board.h"
#include "clusters/identify.h"
#include "lib/core/CHIPError.h"

#include <app-common/zap-generated/attributes/Accessors.h>

#include <stdlib.h>

#include <zephyr/logging/log.h>

#if DT_HAS_COMPAT_STATUS_OKAY(sensirion_sht4x)
#include <zephyr/drivers/sensor.h>
#define USE_SHT4X 1
const device *sSht4xDev = DEVICE_DT_GET_ONE(sensirion_sht4x);
#endif


#ifdef CONFIG_BME680
#include <zephyr/drivers/sensor.h>

const device *sBme688SensorDev = DEVICE_DT_GET_ONE(bosch_bme680);
#endif

LOG_MODULE_DECLARE(app, CONFIG_CHIP_APP_LOG_LEVEL);

#if DT_NODE_HAS_PROP(DT_PATH(zephyr_user), io_channels)
#include <zephyr/drivers/adc.h>
#define USE_VDD_BATTERY 1
const adc_dt_spec sVddAdc = ADC_DT_SPEC_GET(DT_PATH(zephyr_user));
constexpr chip::EndpointId kPowerSourceEndpointId = 0;

/* Supply voltage in mV, or negative errno */
int32_t ReadVddMv()
{
	static bool sSetup;
	if (!sSetup) {
		if (!adc_is_ready_dt(&sVddAdc) || adc_channel_setup_dt(&sVddAdc) != 0) {
			return -ENODEV;
		}
		sSetup = true;
	}
	int16_t raw = 0;
	adc_sequence seq = {};
	seq.buffer = &raw;
	seq.buffer_size = sizeof(raw);
	adc_sequence_init_dt(&sVddAdc, &seq);
	int rc = adc_read_dt(&sVddAdc, &seq);
	if (rc) {
		return rc;
	}
	int32_t mv = raw;
	adc_raw_to_millivolts_dt(&sVddAdc, &mv);
	return mv;
}

/* CR2450 (lithium) discharge curve is flat around 2.9 V, so use a table, result 0..200 (half-percent units) */
uint8_t CoinCellHalfPercent(int32_t mv)
{
	static const int32_t kMv[] = { 2200, 2500, 2700, 2800, 2900, 2950 };
	static const int32_t kHp[] = { 0, 20, 60, 100, 160, 200 };
	if (mv <= kMv[0]) {
		return 0;
	}
	for (size_t i = 1; i < ARRAY_SIZE(kMv); i++) {
		if (mv < kMv[i]) {
			return static_cast<uint8_t>(kHp[i - 1] + (kHp[i] - kHp[i - 1]) * (mv - kMv[i - 1]) / (kMv[i] - kMv[i - 1]));
		}
	}
	return 200;
}

void UpdateBattery()
{
	using namespace chip::app::Clusters::PowerSource;
	int32_t mv = ReadVddMv();
	if (mv < 0) {
		LOG_ERR("VDD read failed %d", mv);
		Attributes::Status::Set(kPowerSourceEndpointId, PowerSourceStatusEnum::kUnavailable);
		return;
	}
	Attributes::Status::Set(kPowerSourceEndpointId, PowerSourceStatusEnum::kActive);
	Attributes::BatPresent::Set(kPowerSourceEndpointId, true);
	Attributes::BatVoltage::Set(kPowerSourceEndpointId, static_cast<uint32_t>(mv));
	Attributes::BatPercentRemaining::Set(kPowerSourceEndpointId, CoinCellHalfPercent(mv));
	BatChargeLevelEnum level = mv < 2400 ? BatChargeLevelEnum::kCritical :
				   mv < 2600 ? BatChargeLevelEnum::kWarning : BatChargeLevelEnum::kOk;
	Attributes::BatChargeLevel::Set(kPowerSourceEndpointId, level);
	Attributes::BatReplacementNeeded::Set(kPowerSourceEndpointId, level != BatChargeLevelEnum::kOk);
}
#endif

using namespace ::chip;
using namespace ::chip::app;
using namespace ::chip::DeviceLayer;

namespace
{
constexpr chip::EndpointId kTemperatureSensorEndpointId = 1;

Nrf::Matter::IdentifyCluster sIdentifyCluster(kTemperatureSensorEndpointId);

constexpr int kTemperatureDelta = 20; /* 0.2 C, in 0.01 C */
constexpr int kHumidityDelta = 200; /* 2 %RH, in 0.01 % */
constexpr uint32_t kBatteryEveryNthMeasurement = 72; /* 6 h */
int sLastTemperature;
int sLastHumidity;

/* Status LED for a coin cell. Nordic's default keeps the LED on for as long as the device is paired (~1 mA through
 * R3, flat cell in a month). Here: blink while pairing, on for 3 s once on the network, otherwise off. */
constexpr int kJoinedLedOnMs = 3000;

void LedOffTimerCallback(k_timer *)
{
	Nrf::PostTask([] {
		if (Nrf::GetBoard().GetDeviceState() == Nrf::DeviceState::DeviceProvisioned) {
			Nrf::GetBoard().GetLED(Nrf::DeviceLeds::LED1).Set(false);
		}
	});
}
K_TIMER_DEFINE(sLedOffTimer, LedOffTimerCallback, nullptr);

void CoinCellLedHandler()
{
	Nrf::LEDWidget &led = Nrf::GetBoard().GetLED(Nrf::DeviceLeds::LED1);
	k_timer_stop(&sLedOffTimer);
	led.Set(false);

	switch (Nrf::GetBoard().GetDeviceState()) {
	case Nrf::DeviceState::DeviceAdvertisingBLE:
		led.Blink(Nrf::LedConsts::StatusLed::Disconnected::kOn_ms,
			  Nrf::LedConsts::StatusLed::Disconnected::kOff_ms);
		break;
	case Nrf::DeviceState::DeviceConnectedBLE:
		led.Blink(Nrf::LedConsts::StatusLed::BleConnected::kOn_ms,
			  Nrf::LedConsts::StatusLed::BleConnected::kOff_ms);
		break;
	case Nrf::DeviceState::DeviceProvisioned:
		led.Set(true);
		k_timer_start(&sLedOffTimer, K_MSEC(kJoinedLedOnMs), K_NO_WAIT);
		break;
	default:
		break;
	}
}

#ifdef CONFIG_CHIP_ICD_UAT_SUPPORT
#ifdef CONFIG_NCS_SAMPLE_MATTER_USE_DEFAULT_BUTTON_HANDLER
#define UAT_BUTTON_MASK DK_BTN3_MSK
#endif
#endif

#ifndef CONFIG_NCS_SAMPLE_MATTER_USE_DEFAULT_BUTTON_HANDLER
constexpr int kSoftwareUpdateTimeout = 1500;
constexpr int kUatTimeout = 1500;
constexpr int kFactoryResetTimeout = 3000;
constexpr int kUatBlinkPeriod = 200;
ButtonState sBtnState = ButtonState::None;
k_timer sBtn1Timer;
#endif

} /* namespace */

void HandleUAT()
{
#ifdef CONFIG_CHIP_ICD_UAT_SUPPORT
	LOG_INF("ICD UserActiveMode has been triggered.");
	Server::GetInstance().GetICDManager().OnNetworkActivity();
#endif
}
/* nRF54T15 TAG has only a single button,
 * therefore the default handler for factory data and software update had to be overriden.
 * On other DK's only UAT is handled by the application.
 */
void AppTask::ButtonEventHandler(Nrf::ButtonState state, Nrf::ButtonMask hasChanged)
{
#ifdef CONFIG_NCS_SAMPLE_MATTER_USE_DEFAULT_BUTTON_HANDLER
	if (UAT_BUTTON_MASK & state & hasChanged) {
		HandleUAT();
	}
#else
	if (DK_BTN1_MSK & hasChanged) {
		if (DK_BTN1_MSK & state) {
			LOG_INF("Release the button within %ums to trigger Software Update", kSoftwareUpdateTimeout);
			k_timer_start(&sBtn1Timer, K_MSEC(kSoftwareUpdateTimeout), K_NO_WAIT);
			sBtnState = ButtonState::SoftwareUpdate;
		} else {
			if (sBtnState == ButtonState::SoftwareUpdate) {
#ifndef CONFIG_NCS_SAMPLE_MATTER_CUSTOM_BLUETOOTH_ADVERTISING
				if (Nrf::GetBoard().GetDeviceState() == Nrf::DeviceState::DeviceProvisioned) {
/* In this case we need to run only Bluetooth LE SMP advertising if it is available */
#ifdef CONFIG_CHIP_DFU_OVER_BT_SMP
					GetDFUOverSMP().StartServer();
#else
					LOG_INF("Software update is disabled");
#endif
				} else {
					/* In this case we start both Bluetooth LE SMP and Matter advertising at the
					 * same time */
					Nrf::GetBoard().StartBLEAdvertisement();
				}
#endif
			} else if (sBtnState == ButtonState::UAT) {
				HandleUAT();
			}
			/* Restore LED's state and cancel the timer */
			k_timer_stop(&sBtn1Timer);
			sBtnState = ButtonState::None;
			Nrf::GetBoard().RestoreAllLedsState();
			Nrf::GetBoard().RunLedStateHandler();
		}
	}
#endif
}
#ifndef CONFIG_NCS_SAMPLE_MATTER_USE_DEFAULT_BUTTON_HANDLER
void ButtonTimerEventHandler()
{
	if (sBtnState == ButtonState::SoftwareUpdate) {
		LOG_INF("Release the button within %ums to trigger UAT", kUatTimeout);
		k_timer_start(&sBtn1Timer, K_MSEC(kUatTimeout), K_NO_WAIT);
		sBtnState = ButtonState::UAT;

		/* Turn off all LEDs before starting blink to make sure blink is coordinated. */
		Nrf::GetBoard().ResetAllLeds();
		Nrf::GetBoard().ForEachLED([](Nrf::LEDWidget &led) { led.Blink(kUatBlinkPeriod); });
	} else if (sBtnState == ButtonState::UAT) {
		LOG_INF("Factory reset has been triggered. Release button within %ums to cancel.",
			kFactoryResetTimeout);

		/* Start timer for sFactoryResetTimeout to allow user to cancel, if required. */
		k_timer_start(&sBtn1Timer, K_MSEC(kFactoryResetTimeout), K_NO_WAIT);
		sBtnState = ButtonState::None;

		Nrf::GetBoard().ForEachLED([](Nrf::LEDWidget &led) { led.Blink(Nrf::LedConsts::kBlinkRate_ms); });
		/* If we reached here, the button was held past FactoryResetTriggerTimeout, initiate factory reset */
	} else if (sBtnState == ButtonState::None) {
		/* Actually trigger Factory Reset */
		chip::Server::GetInstance().ScheduleFactoryReset();
	}
}

void ButtonTimerTimeoutCallback(k_timer *timer)
{
	Nrf::PostTask([] { ButtonTimerEventHandler(); });
}

#endif

void AppTask::UpdateTemperatureMeasurement()
{
#if defined(USE_SHT4X)
	/* SHT40: temperature in 0.01 C, humidity in 0.01 %RH */
	int rc = sensor_sample_fetch(sSht4xDev);
	if (rc == 0) {
		sensor_value t, h;
		if (sensor_channel_get(sSht4xDev, SENSOR_CHAN_AMBIENT_TEMP, &t) == 0) {
			mCurrentTemperature = static_cast<int16_t>(t.val1 * 100 + t.val2 / 10000);
		}
		if (sensor_channel_get(sSht4xDev, SENSOR_CHAN_HUMIDITY, &h) == 0) {
			int32_t rh = h.val1 * 100 + h.val2 / 10000;
			mCurrentHumidity = static_cast<uint16_t>(CLAMP(rh, 0, 10000));
		}
		mSensorOk = true;
	} else {
		LOG_ERR("SHT4x fetch failed: %d", rc);
		mSensorOk = false;
	}
#elif defined(CONFIG_BME680)
	/* Real data from the onboard sensor*/
	int result = sensor_sample_fetch(sBme688SensorDev);
	if (result == 0) {
		sensor_value temperature;
		int result = sensor_channel_get(sBme688SensorDev, SENSOR_CHAN_AMBIENT_TEMP, &temperature);
		if (result == 0) {
			/* Defined by cluster temperature measured value = 100 x temperature in degC with resolution of
			 * 0.01 degC. val1 is an integer part of the value and val2 is fractional part in one-millionth
			 * parts. To achieve resolution of 0.01 degC val2 needs to be divided by 10000. */
			mCurrentTemperature = static_cast<int16_t>(temperature.val1 * 100 + temperature.val2 / 10000);
			LOG_DBG("New temperature measurement %d.%d *C", temperature.val1, temperature.val2);
		} else {
			LOG_ERR("Getting temperature measurement data from BME688 failed with: %d", result);
		}
	} else {
		LOG_ERR("Fetching data from BME688 sensor failed with: %d", result);
	}
#else
	/* Linear temperature increase that is wrapped around to min value after reaching the max value. */
	if (mCurrentTemperature < mTemperatureSensorMaxValue) {
		mCurrentTemperature += kTemperatureMeasurementStep;
	} else {
		mCurrentTemperature = mTemperatureSensorMinValue;
	}
#endif
}

void AppTask::UpdateTemperatureTimeoutCallback(k_timer *timer)
{
	if (!timer || !timer->user_data) {
		return;
	}

	DeviceLayer::PlatformMgr().ScheduleWork(
		[](intptr_t p) {
			AppTask &app = AppTask::Instance();
			app.UpdateTemperatureMeasurement();

			/* Only touch the Matter attributes (= radio report) when the value moved enough since the last
			 * one sent. Compared to the last SENT value, so a slow drift still gets through. */
			static bool sSent;
#if defined(USE_SHT4X)
			const bool valid = app.IsSensorOk();
			const bool humidityMoved = abs(app.GetCurrentHumidity() - sLastHumidity) >= kHumidityDelta;
#else
			const bool valid = true;
			const bool humidityMoved = false;
#endif
			const bool temperatureMoved =
				abs(app.GetCurrentTemperature() - sLastTemperature) >= kTemperatureDelta;

			if (valid && (!sSent || temperatureMoved || humidityMoved)) {
				/* The radio wakes up anyway, so send both */
				Protocols::InteractionModel::Status status =
					Clusters::TemperatureMeasurement::Attributes::MeasuredValue::Set(
						kTemperatureSensorEndpointId, app.GetCurrentTemperature());
				if (status != Protocols::InteractionModel::Status::Success) {
					LOG_ERR("Updating temperature measurement failed %x", to_underlying(status));
				}
#if defined(USE_SHT4X)
				Clusters::RelativeHumidityMeasurement::Attributes::MeasuredValue::Set(
					kTemperatureSensorEndpointId, app.GetCurrentHumidity());
#endif
				sLastTemperature = app.GetCurrentTemperature();
				sLastHumidity = app.GetCurrentHumidity();
				sSent = true;
			}
#if defined(USE_VDD_BATTERY)
			static uint32_t sTick;
			if (sTick++ % kBatteryEveryNthMeasurement == 0) {
				UpdateBattery();
			}
#endif
		},
		reinterpret_cast<intptr_t>(timer->user_data));
}

CHIP_ERROR AppTask::Init()
{
	/* Initialize Matter stack */
	ReturnErrorOnFailure(Nrf::Matter::PrepareServer());

	if (!Nrf::GetBoard().Init(ButtonEventHandler, CoinCellLedHandler)) {
		LOG_ERR("User interface initialization failed.");
		return CHIP_ERROR_INCORRECT_STATE;
	}

	/* Register Matter event handler that controls the connectivity status LED based on the captured Matter network
	 * state. */
	ReturnErrorOnFailure(Nrf::Matter::RegisterEventHandler(Nrf::Board::DefaultMatterEventHandler, 0));
#if defined(USE_SHT4X)
	if (!device_is_ready(sSht4xDev)) {
		LOG_ERR("SHT4x sensor not ready");
	}
#endif
#ifdef CONFIG_BME680
	if (!device_is_ready(sBme688SensorDev)) {
		LOG_ERR("BME688 sensor device not ready");
		return chip::System::MapErrorZephyr(-ENODEV);
	}
#endif

	ReturnErrorOnFailure(sIdentifyCluster.Init());

	return Nrf::Matter::StartServer();
}

CHIP_ERROR AppTask::StartApp()
{
	ReturnErrorOnFailure(Init());

	DataModel::Nullable<int16_t> val;
	Protocols::InteractionModel::Status status =
		Clusters::TemperatureMeasurement::Attributes::MinMeasuredValue::Get(kTemperatureSensorEndpointId, val);

	if (status != Protocols::InteractionModel::Status::Success || val.IsNull()) {
		LOG_ERR("Failed to get temperature measurement min value %x", to_underlying(status));
		return CHIP_ERROR_INCORRECT_STATE;
	}

	mTemperatureSensorMinValue = val.Value();

	status = Clusters::TemperatureMeasurement::Attributes::MaxMeasuredValue::Get(kTemperatureSensorEndpointId, val);

	if (status != Protocols::InteractionModel::Status::Success || val.IsNull()) {
		LOG_ERR("Failed to get temperature measurement max value %x", to_underlying(status));
		return CHIP_ERROR_INCORRECT_STATE;
	}

	mTemperatureSensorMaxValue = val.Value();

	k_timer_init(&mTimer, AppTask::UpdateTemperatureTimeoutCallback, nullptr);
	k_timer_user_data_set(&mTimer, this);
	k_timer_start(&mTimer, K_MSEC(1000), K_MSEC(kTemperatureMeasurementIntervalMs));
#ifndef CONFIG_NCS_SAMPLE_MATTER_USE_DEFAULT_BUTTON_HANDLER
	k_timer_init(&sBtn1Timer, &ButtonTimerTimeoutCallback, nullptr);
#endif
	while (true) {
		Nrf::DispatchNextTask();
	}

	return CHIP_NO_ERROR;
}
