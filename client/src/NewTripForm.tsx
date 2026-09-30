import "./newTripForm.css";

function NewTripForm() {
  return (
    <div className="form">
      <div className="new-trip-header">New Trip</div>
      <div className="trip-title">
        <div className="label">Trip Title</div>
        <div className="input">
          <div className="text-wrapper">Value</div>
        </div>
      </div>
      <div className="row">
        <div className="div">
          <div className="label">Start Date</div>
          <div className="value-wrapper">
            <div className="value">MM/DD/YYYY</div>
          </div>
        </div>
        <div className="div">
          <div className="label">End Date</div>
          <div className="value-wrapper">
            <div className="value">MM/DD/YYYY</div>
          </div>
        </div>
        <div className="budget">
          <div className="label">Budget</div>
          <div className="input">
            <div className="text-wrapper">Value</div>
          </div>
        </div>
      </div>
      <div className="edit-permission">
        <div className="checkbox-and-label">
          <div className="radio">
            <div className="radio-2" />
          </div>
          <div className="label-2">Participants can edit</div>
        </div>
      </div>
      <button className="button-group">
        <button className="button">
          <div className="button-2">Submit</div>
        </button>
      </button>
    </div>
  );
};

export default NewTripForm;
